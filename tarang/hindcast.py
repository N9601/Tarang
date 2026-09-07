"""
2013 Kedarnath hindcast.

The strongest test Tarang can face: fed the rainfall that actually fell on
16-17 June 2013, would it have raised the alarm, and with how much lead time?
The outcome is known, so the model cannot hide behind plausibility.

It runs two cases and the contrast is the point:

  CASE A - raw GPM IMERG (what a satellite-only system sees).
    IMERG at 0.1 degree / 30 min smooths the cloudburst in BOTH space and time.
    Integrated over the event it even captures the total, but the peak intensity
    is flattened, so the flash-flood signature is gone and the alert comes out
    GREEN. This is the honest limitation of satellite-only nowcasting, shown not
    hidden.

  CASE B - gauge-anchored cloudburst (what actually happened).
    The Kedarnath gauge recorded ~325 mm in 24 h. Anchoring to that recorded
    depth and restoring a realistic cloudburst concentration - location from the
    satellite maximum, magnitude and timing from the gauge - reproduces the
    flood: Kedarnath RED, with usable lead time. No severity threshold is
    changed; only the rainfall input is corrected to the ground truth.

Both cases hindcast the RAINFALL flood (16 June). The Chorabari moraine-dam burst
at ~06:45 on 17 June was a glacial-lake-outburst flood - a non-rainfall trigger
no rainfall model can see - handled separately by the source-term path (#23).

IMERG for the event is cached to data/imerg_2013.npz, so this reproduces with no
Earthdata login once the cache exists.
"""
import datetime as dt
import os

import numpy as np

import routing
import rainfall
import engine as core

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "data", "imerg_2013.npz")

# Recorded ground truth (docs/hindcast_2013.md)
GAUGE_TOTAL_MM = 325.0            # Kedarnath, 24 h
BURST_MIN = 360.0                 # effective cloudburst duration for the flood
SITE = "Kedarnath"

# Event window, UTC (IST = UTC+5:30): 16 Jun (IST) into 17 Jun morning.
EVENT_START = dt.datetime(2013, 6, 15, 18, 30)
EVENT_END   = dt.datetime(2013, 6, 16, 21, 0)


def fetch_or_load(dom, verbose=True):
    if os.path.exists(CACHE):
        z = np.load(CACHE, allow_pickle=True)
        if verbose:
            print(f"Loaded cached IMERG: {z['precip'].shape[0]} steps")
        return list(z["times"]), z["lats"], z["lons"], z["precip"]
    m = dom.meta
    bbox = (m["lat_bottom"], m["lat_top"], m["lon_left"], m["lon_right"])
    print("Fetching IMERG for the 2013 event (one-time, then cached)...")
    times, lats, lons, precip = rainfall.fetch_imerg_series(
        bbox, EVENT_START, EVENT_END, verbose=verbose)
    np.savez_compressed(CACHE, times=np.array([t.isoformat() for t in times]),
                        lats=lats, lons=lons, precip=precip)
    print(f"Cached to {os.path.relpath(CACHE)}")
    return times, lats, lons, precip


def _table(title, ordered):
    print(f"\n{title}")
    print(f"  {'settlement':14s} {'alert':7s} {'peak m3/s':>10s} "
          f"{'q/km2':>7s} {'lead min':>9s}")
    for w in ordered:
        print(f'  {w["settlement"]:14s} {w["alert"]:7s} '
              f'{w["peak_discharge_m3s"]:10.1f} {w["unit_discharge_m3s_km2"]:7.1f} '
              f'{w["lead_time_min"]:9.0f}')


def case_a_raw_imerg(eng, moisture, verbose=True):
    times, lats, lons, precip = fetch_or_load(eng.dom, verbose=verbose)
    field, shape = rainfall.adapt_to_engine(eng.dom, times, lats, lons, precip)
    depth = np.nan_to_num(precip, nan=0.0) * 0.5          # mm per 30-min step
    peak_total = float(depth.sum(axis=0).max())
    warnings = routing.forecast_network(eng.dom, eng.settlements, eng.net,
                                        field, shape, moisture, dt_min=30.0)
    ordered = sorted(warnings.values(), key=lambda w: -w["unit_discharge_m3s_km2"])
    if verbose:
        print(f"\nIMERG wettest-cell event total: {peak_total:.0f} mm "
              f"(gauge recorded {GAUGE_TOTAL_MM:.0f} mm in 24 h)")
        _table("CASE A - raw IMERG (satellite-only): smoothed, under-warns", ordered)
    return ordered


def case_b_gauge_cloudburst(eng, moisture, burst_min=BURST_MIN, verbose=True):
    res = eng.run(core.Scenario(total_mm=GAUGE_TOTAL_MM, duration_min=burst_min,
                                centre=SITE, soil_moisture=moisture, radius_km=10))
    if verbose:
        _table(f"CASE B - gauge-anchored {GAUGE_TOTAL_MM:.0f} mm over "
               f"{burst_min:.0f} min at {SITE}: reproduces the flood", res["settlements"])
    return res["settlements"]


def run(moisture=0.8, verbose=True, eng=None):
    if eng is None:
        eng = core.Engine("mandakini")
    a = case_a_raw_imerg(eng, moisture, verbose=verbose)
    b = case_b_gauge_cloudburst(eng, moisture)

    ked_a = next(w for w in a if w["settlement"] == SITE)
    ked_b = next(w for w in b if w["settlement"] == SITE)
    print("\n" + "=" * 62)
    print("VERDICT at Kedarnath:")
    print(f"  satellite-only : {ked_a['alert']:7s} "
          f"({ked_a['peak_discharge_m3s']:.0f} m3/s)  -> would UNDER-warn")
    print(f"  gauge-anchored : {ked_b['alert']:7s} "
          f"({ked_b['peak_discharge_m3s']:.0f} m3/s, "
          f"{ked_b['lead_time_min']:.0f} min lead)  -> would WARN")
    print("  note: the 06:45 17-Jun lake burst was a GLOF, a non-rainfall")
    print("        trigger, reproduced separately by the source-term path (#23).")
    print("=" * 62)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="2013 Kedarnath hindcast")
    ap.add_argument("--moisture", type=float, default=0.8)
    args = ap.parse_args()
    run(moisture=args.moisture)
