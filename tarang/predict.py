"""
Flash flood prediction engine.

Ties the real terrain to the hydrology and produces what the problem statement
asks for: hyper-local warnings at settlement level, with usable lead time.

Pipeline per run:

  DEM -> fill -> flow direction -> accumulation -> stream network
      -> per-settlement catchment delineation
      -> curve number adjusted by current soil moisture (from the sensors)
      -> SCS runoff for the forecast/observed rainfall
      -> triangular unit hydrograph -> discharge at the settlement
      -> peak discharge, time to peak (the lead time), severity band
      -> infinite-slope factor of safety for the slopes above the settlement

Terrain products are cached to disk because the routing is the slow part; the
warning loop then runs in well under a second, which is what matters when new
sensor or rainfall data lands.
"""
import json
import os

import numpy as np

import hydrology as hyd
import terrain

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
CACHE = os.path.join(DATA, "terrain_cache.npz")


class Domain:
    """The DEM plus everything derived from it."""

    def __init__(self, name="mandakini", rebuild=False):
        self.dem = np.load(os.path.join(DATA, name + "_dem.npy")).astype(np.float64)
        with open(os.path.join(DATA, name + "_meta.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        self.mpp = self.meta["m_per_px"]
        self.cell_km2 = (self.mpp ** 2) / 1e6

        if os.path.exists(CACHE) and not rebuild:
            z = np.load(CACHE)
            self.filled, self.fdir, self.acc = z["filled"], z["fdir"], z["acc"]
            self.slope = z["slope"]
        else:
            self.filled = terrain.fill_sinks(self.dem)
            self.fdir = terrain.flow_direction(self.filled)
            self.acc = terrain.flow_accumulation(self.fdir, self.filled)
            self.slope = terrain.slope_deg(self.dem, self.mpp)
            np.savez_compressed(CACHE, filled=self.filled, fdir=self.fdir,
                                acc=self.acc, slope=self.slope)
        self.streams = terrain.stream_network(self.acc, min_cells=250)
        self.cn_base = hyd.curve_number(self.slope, self.dem)

        # Anchor curve numbers to real land cover when ISRO Bhuvan LULC
        # fractions have been fetched (scripts/fetch_lulc.py). The heuristic
        # supplies the spatial pattern; the LULC-weighted mean sets its level.
        self.cn_source = "slope/elevation heuristic"
        lulc_path = os.path.join(DATA, name + "_lulc.json")
        if os.path.exists(lulc_path):
            try:
                with open(lulc_path, encoding="utf-8") as f:
                    lu = json.load(f)
                target = hyd.lulc_mean_cn(lu.get("fractions", {}))
                if target is not None:
                    self.cn_base = np.clip(
                        self.cn_base + (target - float(self.cn_base.mean())),
                        55.0, 98.0)
                    self.cn_source = lu.get("source", "ISRO Bhuvan LULC")
            except Exception:
                pass

    # ---- geography helpers
    def rowcol(self, lat, lon):
        m = self.meta
        h, w = self.dem.shape
        r = (m["lat_top"] - lat) / (m["lat_top"] - m["lat_bottom"]) * h
        c = (lon - m["lon_left"]) / (m["lon_right"] - m["lon_left"]) * w
        return int(np.clip(r, 0, h - 1)), int(np.clip(c, 0, w - 1))

    def latlon(self, r, c):
        m = self.meta
        h, w = self.dem.shape
        lat = m["lat_top"] - (r + 0.5) / h * (m["lat_top"] - m["lat_bottom"])
        lon = m["lon_left"] + (c + 0.5) / w * (m["lon_right"] - m["lon_left"])
        return float(lat), float(lon)

    def snap_to_stream(self, r, c, radius=12, min_cells=250):
        """Move a point onto the nearest real channel.

        Hillside settlements sit above the valley floor, and the local maximum
        of flow accumulation next to them is often a trivial gully. Prefer the
        closest cell that carries a genuine channel (accumulation above the
        stream threshold); fall back to the largest channel in range.
        """
        h, w = self.dem.shape
        cands = []
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                rr, cc = r + dr, c + dc
                if 0 <= rr < h and 0 <= cc < w:
                    cands.append((rr, cc, float(self.acc[rr, cc]),
                                  float(np.hypot(dr, dc))))
        real = [x for x in cands if x[2] >= min_cells]
        if real:
            # among genuine channels in reach, take the largest: a valley town
            # is protected against its main stem, not against a side tributary
            real.sort(key=lambda x: -x[2])
            return real[0][0], real[0][1]
        cands.sort(key=lambda x: -x[2])
        return cands[0][0], cands[0][1]


class Settlement:
    """A village or ward being protected, with its upstream catchment."""

    def __init__(self, dom, name, lat, lon, population=0):
        self.name = name
        self.population = population
        r, c = dom.rowcol(lat, lon)
        self.node = dom.snap_to_stream(r, c)
        self.lat, self.lon = dom.latlon(*self.node)
        self.elev = float(dom.dem[self.node])

        self.mask = terrain.catchment(dom.fdir, self.node)
        self.area_km2 = float(self.mask.sum() * dom.cell_km2)

        flen = terrain.flow_length(dom.fdir, dom.filled, self.mask, dom.mpp)
        self.flow_len_m = float(flen.max())
        upstream = dom.dem[self.mask]
        self.drop_m = float(upstream.max() - dom.dem[self.node])
        self.tc_min = hyd.kirpich_minutes(self.flow_len_m, self.drop_m)
        self.mean_slope = float(dom.slope[self.mask].mean())
        self.max_elev = float(upstream.max())

    def summary(self):
        return {
            "name": self.name, "population": self.population,
            "lat": round(self.lat, 4), "lon": round(self.lon, 4),
            "elevation_m": round(self.elev),
            "catchment_km2": round(self.area_km2, 1),
            "flow_path_km": round(self.flow_len_m / 1000.0, 1),
            "relief_m": round(self.drop_m),
            "mean_slope_deg": round(self.mean_slope, 1),
            "time_of_concentration_min": round(self.tc_min, 1),
        }


def severity(peak_q, area_km2):
    """Band the peak by unit discharge, which is comparable across catchments."""
    q_per_km2 = peak_q / max(area_km2, 0.1)
    if q_per_km2 > 12:
        return "RED", "severe flash flood likely"
    if q_per_km2 > 6:
        return "ORANGE", "significant flooding expected"
    if q_per_km2 > 2.5:
        return "YELLOW", "minor flooding possible"
    return "GREEN", "no significant flooding"


def forecast(dom, s, rain_series_mm, soil_moisture, dt_min=5.0,
             soil_depth_m=1.2):
    """Run one settlement through the model for a given storm and wetness."""
    cn = hyd.amc_adjust(dom.cn_base[s.mask].mean(), soil_moisture)

    # incremental excess: difference of cumulative runoff, so losses are handled
    cum_rain = np.cumsum(rain_series_mm)
    cum_excess = hyd.scs_runoff_mm(cum_rain, cn)
    excess = np.diff(np.concatenate([[0.0], cum_excess]))

    uh = hyd.triangular_uh(s.area_km2, s.tc_min, dt_min)
    q = hyd.route(excess, uh)

    peak_idx = int(np.argmax(q))
    peak_q = float(q[peak_idx])
    time_to_peak = peak_idx * dt_min

    # lead time: from the moment rainfall becomes intense to the peak arriving
    onset = int(np.argmax(np.asarray(rain_series_mm) > 0.5)) if np.any(np.asarray(rain_series_mm) > 0.5) else 0
    lead_min = max(time_to_peak - onset * dt_min, 0.0)

    band, text = severity(peak_q, s.area_km2)

    fs = hyd.factor_of_safety(dom.slope[s.mask], soil_moisture, soil_depth_m)
    steep = dom.slope[s.mask] > 25
    unstable_frac = float((fs[steep] < 1.0).mean()) if steep.any() else 0.0

    return {
        "settlement": s.name,
        "population": s.population,
        "catchment_km2": round(s.area_km2, 1),
        "curve_number": round(float(cn), 1),
        "total_rain_mm": round(float(np.sum(rain_series_mm)), 1),
        "runoff_mm": round(float(cum_excess[-1]), 1),
        "runoff_coefficient": round(float(cum_excess[-1] / max(cum_rain[-1], 1e-6)), 2),
        "peak_discharge_m3s": round(peak_q, 1),
        "unit_discharge_m3s_km2": round(peak_q / max(s.area_km2, 0.1), 2),
        "time_to_peak_min": round(time_to_peak, 1),
        "lead_time_min": round(lead_min, 1),
        "alert": band,
        "message": text,
        "landslide_unstable_slope_pct": round(unstable_frac * 100, 1),
        "hydrograph": [round(float(v), 2) for v in q[:int(24 * 60 / dt_min)]],
        "dt_min": dt_min,
    }


def catchment_storm(dom, s, field, shape):
    """Rainfall series for one catchment under a spatially explicit storm.

    field is the normalised spatial pattern (1.0 at the storm centre), shape is
    the temporal hyetograph at the centre. The catchment sees the temporal shape
    scaled by the mean of the field over its own area, so a storm sitting over
    the headwaters barely wets a downstream basin.
    """
    factor = float(field[s.mask].mean())
    return np.asarray(shape, float) * factor


def load_settlements(dom, path=None):
    path = path or os.path.join(DATA, "settlements.json")
    out = []
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    for v in rows:
        out.append(Settlement(dom, v["name"], v["lat"], v["lon"], v.get("population", 0)))
    return out
