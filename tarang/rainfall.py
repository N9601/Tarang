"""
Live rainfall ingestion - NASA GPM IMERG.

Turns the synthetic scenario storm into a real one. GPM IMERG is NASA's merged
satellite precipitation product: near-global, half-hourly, 0.1 degree, free with
an Earthdata login. This module pulls the precipitation over a catchment's
bounding box for a time window and adapts it into the (spatial field, temporal
shape) pair the engine already understands, so nothing downstream changes.

Two design choices worth stating:

  * Only `requests` and `numpy` are used. IMERG is fetched over GES DISC
    OPeNDAP as an ASCII subset, so there is no earthaccess / h5py / HDF5 stack
    to install on every machine. The trade is a bit of URL and parsing code
    here instead.

  * Authentication is the standard Earthdata URS flow: a redirect to
    urs.earthdata.nasa.gov and back. `requests` strips auth on a host change,
    so we re-attach it on the redirect (the documented NASA recipe). Credentials
    come from ~/.netrc and are never stored in this repo.

Credentials (~/.netrc, chmod 600):

    machine urs.earthdata.nasa.gov login YOUR_USERNAME password YOUR_PASSWORD

The adaptation (IMERG cube -> engine storm) is verified offline with a synthetic
cube; the live fetch needs your login and a network connection, so you run it.
"""
import argparse
import datetime as dt
import io
import os

import numpy as np

# GES DISC OPeNDAP roots for IMERG half-hourly, V07. "final" is the research
# product (months behind, used by the hindcast); "early" is the near-real-time
# run (about 4 hours behind, used by the live monitor).
IMERG_ROOT = ("https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/"
              "GPM_3IMERGHH.07")
IMERG_EARLY_ROOT = ("https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/"
                    "GPM_3IMERGHHE.07")
URS_HOST = "urs.earthdata.nasa.gov"


# --------------------------------------------------------------------------
# Earthdata-authenticated session
# --------------------------------------------------------------------------
def _session():
    """A session that authenticates to Earthdata from ~/.netrc.

    The Earthdata login is a redirect: a request to GES DISC (no credentials in
    .netrc for that host) bounces to urs.earthdata.nasa.gov, which DOES have an
    entry. requests' own rebuild_auth re-reads .netrc for each redirect host and
    attaches Basic auth there, then URS redirects back with a session cookie.

    So no custom auth handling is needed - and an earlier version that overrode
    rebuild_auth actually broke this by suppressing that per-host re-read, which
    is why URS returned 'Access denied' despite a correct login. A plain session
    with a cookie jar is exactly right.
    """
    import requests   # lazy: only the live fetch needs it, keeping the
                      # serverless bundle to numpy alone (hindcast uses the cache)
    s = requests.Session()
    s.headers.update({"User-Agent": "Tarang/0.1 (SIH26192)"})
    return s


# --------------------------------------------------------------------------
# IMERG grid arithmetic
# --------------------------------------------------------------------------
# IMERG is a fixed 0.1-degree global grid, longitude-major, cell centres at
# -179.95 + 0.1*i (lon) and -89.95 + 0.1*j (lat).
IMERG_DLL = 0.1
IMERG_LON0 = -179.95
IMERG_LAT0 = -89.95
IMERG_NLON = 3600
IMERG_NLAT = 1800


def _lon_index(lon):
    return int(np.clip(round((lon - IMERG_LON0) / IMERG_DLL), 0, IMERG_NLON - 1))


def _lat_index(lat):
    return int(np.clip(round((lat - IMERG_LAT0) / IMERG_DLL), 0, IMERG_NLAT - 1))


def _granule_url(t: dt.datetime, run="final"):
    """OPeNDAP path + filename for the half-hour granule starting at t.

    IMERG granule names encode the start second-of-day; half-hours start at
    :00 (second 0) and :30 (second 1800), and the E time is the half-hour end.
    The Early run uses the same layout with a 3B-HHR-E prefix.
    """
    doy = t.timetuple().tm_yday
    start = t.replace(second=0, microsecond=0)
    end = start + dt.timedelta(minutes=29, seconds=59)
    mod = start.hour * 60 + start.minute                  # start MINUTE-of-day
    prefix = "3B-HHR-E" if run == "early" else "3B-HHR"
    root = IMERG_EARLY_ROOT if run == "early" else IMERG_ROOT
    ver = "V07C" if run == "early" else "V07B"     # Early run publishes V07C
    fn = (f"{prefix}.MS.MRG.3IMERG.{start:%Y%m%d}-"
          f"S{start:%H%M%S}-E{end:%H%M%S}.{mod:04d}.{ver}.HDF5")
    return f"{root}/{t:%Y}/{doy:03d}/{fn}"


# --------------------------------------------------------------------------
# Fetch
# --------------------------------------------------------------------------
def fetch_imerg_series(bbox, start, end, session=None, verbose=True, run="final"):
    """Pull IMERG precipitation over a bbox for [start, end), every 30 min.

    bbox is (lat_bottom, lat_top, lon_left, lon_right) in degrees.
    Returns (times, lats, lons, precip) where precip has shape
    [n_times, n_lat, n_lon] in mm/hr, with NaN for missing.
    """
    lat_b, lat_t, lon_l, lon_r = bbox
    j0, j1 = sorted((_lat_index(lat_b), _lat_index(lat_t)))
    i0, i1 = sorted((_lon_index(lon_l), _lon_index(lon_r)))
    lats = IMERG_LAT0 + IMERG_DLL * np.arange(j0, j1 + 1)
    lons = IMERG_LON0 + IMERG_DLL * np.arange(i0, i1 + 1)

    sess = session or _session()
    times, frames = [], []
    t = start
    while t < end:
        url = (f"{_granule_url(t, run)}.ascii?"
               f"precipitation[0][{i0}:{i1}][{j0}:{j1}]")
        try:
            r = sess.get(url, timeout=60, allow_redirects=True)
            r.raise_for_status()
            grid = _parse_opendap_ascii(r.text, len(lons), len(lats))
            frames.append(grid)
            times.append(t)
            if verbose:
                print(f"  {t:%Y-%m-%d %H:%M}  mean {np.nanmean(grid):6.2f} mm/hr")
        except Exception as e:
            if verbose:
                print(f"  {t:%Y-%m-%d %H:%M}  skipped ({type(e).__name__})")
        t += dt.timedelta(minutes=30)

    if not frames:
        raise RuntimeError("no IMERG granules fetched; check login and network")
    return times, lats, lons, np.array(frames)


def _parse_opendap_ascii(text, nlon, nlat):
    """Parse an OPeNDAP .ascii body into a [nlat, nlon] mm/hr array.

    IMERG stores precipitation as [lon][lat]; we return it lat-major. The ascii
    format lists the variable, then a header line, then one data row per lon
    index. Fill values (< 0) become NaN.
    """
    vals = []
    for line in text.splitlines():
        line = line.strip()
        if not line or "," not in line:
            continue
        # data rows look like: "precipitation[0][3], 0.1, 0.2, ..."
        head, _, rest = line.partition(",")
        if "[" not in head:
            continue
        row = [float(x) for x in rest.split(",") if x.strip() != ""]
        if row:
            vals.append(row)
    if not vals:
        raise ValueError("no data rows in OPeNDAP ascii response")
    arr = np.array(vals, float)             # [lon, lat]
    arr = np.where(arr < 0, np.nan, arr)
    return arr.T                            # -> [lat, lon]


# --------------------------------------------------------------------------
# Adapt an IMERG cube to the engine's (field, shape) storm inputs
# --------------------------------------------------------------------------
def adapt_to_engine(dom, times, lats, lons, precip, dt_min=30.0):
    """Turn an IMERG cube into the spatial field + temporal shape the engine uses.

    field : the event-total rainfall sampled onto the DEM grid, normalised so the
            wettest cell is 1.0 (the spatial pattern).
    shape : the rainfall depth per timestep at that wettest cell, in mm (the
            hyetograph at the storm centre).

    This matches the engine's contract exactly: forecast_network multiplies
    shape by field.mean() over each catchment, so a catchment under the storm
    core sees close to the full depth and one at the edge sees a fraction. Using
    the centre hyetograph rather than a basin-mean is what keeps a localised
    cloudburst from being averaged away across the whole bounding box.
    """
    precip = np.nan_to_num(precip, nan=0.0)          # mm/hr
    depth_per_step = precip * (dt_min / 60.0)        # mm in each half hour
    event_total = depth_per_step.sum(axis=0)         # [lat, lon] mm

    # the wettest IMERG cell is the storm centre
    jp, ip = np.unravel_index(int(np.argmax(event_total)), event_total.shape)
    peak_total = float(event_total[jp, ip])

    field = _sample_to_dem(dom, lats, lons, event_total)
    field = field / peak_total if peak_total > 0 else field

    shape = depth_per_step[:, jp, ip]                # hyetograph at the centre
    return field, shape


def _sample_to_dem(dom, lats, lons, grid):
    """Nearest-neighbour sample a coarse lat/lon grid onto the DEM grid.

    IMERG at 0.1 degree is far coarser than the DEM, so nearest-neighbour is
    honest: it does not invent detail the satellite never saw.
    """
    h, w = dom.dem.shape
    m = dom.meta
    rows = np.linspace(m["lat_top"], m["lat_bottom"], h)
    cols = np.linspace(m["lon_left"], m["lon_right"], w)
    ri = np.clip(np.searchsorted(np.sort(lats), rows), 0, len(lats) - 1)
    # lats ascending; rows descending -> map via nearest
    ri = np.array([int(np.argmin(np.abs(lats - la))) for la in rows])
    ci = np.array([int(np.argmin(np.abs(lons - lo))) for lo in cols])
    return grid[np.ix_(ri, ci)]


# --------------------------------------------------------------------------
# A synthetic IMERG cube, for offline testing without a login
# --------------------------------------------------------------------------
def synthetic_cube(bbox, n_steps=24, peak_mm_hr=40.0, centre_frac=(0.35, 0.5)):
    """A moving, decaying convective cell on a coarse IMERG-like grid.

    Lets the adaptation and engine path be exercised end to end with no network.
    """
    lat_b, lat_t, lon_l, lon_r = bbox
    lats = np.arange(lat_b, lat_t, IMERG_DLL)
    lons = np.arange(lon_l, lon_r, IMERG_DLL)
    Lat, Lon = np.meshgrid(lats, lons, indexing="ij")
    cy = lat_b + centre_frac[1] * (lat_t - lat_b)
    cx = lon_l + centre_frac[0] * (lon_r - lon_l)
    times, frames = [], []
    t0 = dt.datetime(2013, 6, 16, 12, 0)
    for k in range(n_steps):
        temporal = np.exp(-((k / n_steps - 0.4) ** 2) / (2 * 0.16 ** 2))
        d2 = (Lat - cy) ** 2 + (Lon - (cx + 0.02 * k)) ** 2
        frame = peak_mm_hr * temporal * np.exp(-d2 / (2 * 0.05 ** 2))
        frames.append(frame)
        times.append(t0 + dt.timedelta(minutes=30 * k))
    return times, lats, lons, np.array(frames)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _bbox_from_domain(name="mandakini"):
    import predict
    dom = predict.Domain(name)
    m = dom.meta
    return dom, (m["lat_bottom"], m["lat_top"], m["lon_left"], m["lon_right"])


def main():
    ap = argparse.ArgumentParser(description="Fetch GPM IMERG rainfall for a catchment")
    ap.add_argument("--start", help="UTC start, YYYY-MM-DDTHH:MM")
    ap.add_argument("--end", help="UTC end, YYYY-MM-DDTHH:MM")
    ap.add_argument("--domain", default="mandakini")
    ap.add_argument("--demo", action="store_true",
                    help="use a synthetic storm instead of fetching (no login needed)")
    ap.add_argument("--moisture", type=float, default=0.6)
    args = ap.parse_args()

    dom, bbox = _bbox_from_domain(args.domain)

    if args.demo:
        print("DEMO: synthetic IMERG cube (no network).")
        times, lats, lons, precip = synthetic_cube(bbox)
    else:
        if not (args.start and args.end):
            ap.error("--start and --end are required unless --demo")
        start = dt.datetime.fromisoformat(args.start)
        end = dt.datetime.fromisoformat(args.end)
        print(f"Fetching IMERG {start} .. {end} over {args.domain}...")
        times, lats, lons, precip = fetch_imerg_series(bbox, start, end)

    field, shape = adapt_to_engine(dom, times, lats, lons, precip)
    print(f"Adapted: {len(times)} steps, event total "
          f"{shape.sum():.1f} mm basin-mean, spatial field {field.shape}")

    import engine as core
    import routing
    eng = core.Engine(args.domain)
    warnings = routing.forecast_network(eng.dom, eng.settlements, eng.net,
                                        field, shape, args.moisture, dt_min=30.0)
    ordered = sorted(warnings.values(), key=lambda w: -w["unit_discharge_m3s_km2"])
    print(f"\nRainfall-driven forecast ({'synthetic' if args.demo else 'IMERG'}):")
    for w in ordered:
        print(f'  {w["settlement"]:14s} {w["alert"]:7s} '
              f'{w["peak_discharge_m3s"]:8.1f} m3/s  lead {w["lead_time_min"]:5.0f} min')


if __name__ == "__main__":
    main()
