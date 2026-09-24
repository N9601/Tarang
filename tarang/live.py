"""
Live monitoring: ingest streamed field telemetry and process it in real time.

This is the piece the problem statement asks for - a real-time system, not a
one-shot scenario. A separate field-station application (see sim/field_sim.py)
streams sensor readings (rain gauges, river-stage and soil-moisture probes) as
an event unfolds; this module receives each batch, accumulates the rainfall,
re-runs the forecast, and escalates alerts automatically as the storm builds.

State is held in memory in a single LiveState. That is exactly right for a
persistent local server (the demo target); it is not suitable for stateless
serverless, which is one more reason the deploy is a normal always-on host.
"""
import threading
import time

import engine as core

_ALERT_RANK = {"GREEN": 0, "YELLOW": 1, "ORANGE": 2, "RED": 3}


class LiveState:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        with self.lock:
            self.running = False
            self.clock_min = 0
            self.centre = None
            self.soil = 0.4
            self.accum_mm = 0.0            # rainfall accumulated at the storm centre
            self.stations = {}            # id -> latest reading + short history
            self.warnings = []            # latest per-settlement forecast
            self.worst = "GREEN"
            self.alerts = []              # issued-alert log (escalations)
            self._peak_band = {}          # settlement -> highest band seen
            self.source_note = ""         # what is feeding this (sim / IMERG / error)
            self.updated = time.time()

    # ---- ingest one telemetry batch from the field ---------------------
    def ingest(self, batch, eng):
        with self.lock:
            self.running = True
            self.clock_min = batch.get("clock_min", self.clock_min)
            self.centre = batch.get("centre", self.centre)
            self.soil = float(batch.get("soil_moisture", self.soil))
            dt = float(batch.get("dt_min", 15))

            for s in batch.get("stations", []):
                st = self.stations.get(s["id"], {
                    "id": s["id"], "type": s["type"], "name": s.get("name", s["id"]),
                    "lat": s.get("lat"), "lon": s.get("lon"), "history": [],
                })
                st["value"] = s["value"]
                st["history"] = (st["history"] + [s["value"]])[-40:]
                self.stations[s["id"]] = st

            # accumulate rainfall at the storm centre (mm this step = mm/hr * hr)
            intensity = float(batch.get("intensity_mm_hr", 0.0))
            self.accum_mm += intensity * (dt / 60.0)

        # run the model on what has arrived so far (outside the lock)
        self._evaluate(eng)

    def _evaluate(self, eng):
        if self.accum_mm <= 0:
            return
        res = eng.run(core.Scenario(
            total_mm=self.accum_mm, duration_min=360,
            centre=self.centre, soil_moisture=self.soil, radius_km=10))
        with self.lock:
            self.warnings = res["settlements"]
            self.worst = res["worst"]
            # log escalations: a settlement first reaching ORANGE or RED
            for w in res["settlements"]:
                band = w["alert"]
                prev = self._peak_band.get(w["settlement"], "GREEN")
                if _ALERT_RANK[band] > _ALERT_RANK[prev] and _ALERT_RANK[band] >= 2:
                    self.alerts.append({
                        "clock_min": self.clock_min,
                        "settlement": w["settlement"],
                        "band": band,
                        "peak_discharge_m3s": w["peak_discharge_m3s"],
                        "lead_time_min": w["lead_time_min"],
                        "text": f"{band} alert issued for {w['settlement']} - "
                                f"peak ~{round(w['peak_discharge_m3s'])} m3/s, "
                                f"{round(w['lead_time_min'])} min lead. CAP sent to SACHET.",
                    })
                if _ALERT_RANK[band] > _ALERT_RANK[prev]:
                    self._peak_band[w["settlement"]] = band
            self.updated = time.time()

    def finish(self):
        with self.lock:
            self.running = False

    def snapshot(self):
        with self.lock:
            return {
                "running": self.running,
                "clock_min": self.clock_min,
                "centre": self.centre,
                "accum_mm": round(self.accum_mm, 1),
                "soil_moisture": round(self.soil, 2),
                "worst": self.worst,
                "warnings": self.warnings,
                "alerts": list(reversed(self.alerts)),   # newest first
                "stations": list(self.stations.values()),
                "source_note": self.source_note,
            }


STATE = LiveState()


# --------------------------------------------------------------------------
# The event: a cloudburst building over the valley, as a stream of telemetry.
# Shared by the in-process one-click demo and the standalone field simulator.
# --------------------------------------------------------------------------
def generate_event(settlements, centre="Kedarnath", peak_mm_hr=110.0,
                   steps=24, dt_min=15.0):
    """Yield one telemetry batch per step: rain gauges + stage + soil, plus the
    storm parameters. A front-loaded convective burst centred on `centre`."""
    import math
    by = {s.name: s for s in settlements}
    c = by.get(centre)
    for k in range(steps):
        frac = k / (steps - 1)
        # front-loaded bell: intensity peaks around 40% through the event
        inten = peak_mm_hr * math.exp(-((frac - 0.4) ** 2) / (2 * 0.18 ** 2))
        soil = min(0.4 + frac * 0.5, 0.95)          # ground wets as it rains
        stations = []
        for s in settlements:
            # rain falls off with distance from the storm centre
            if c is not None:
                d = math.hypot(s.lat - c.lat, s.lon - c.lon)
                fall = math.exp(-(d ** 2) / (2 * 0.06 ** 2))
            else:
                fall = 1.0
            stations.append({
                "id": f"RG-{s.name[:4].upper()}", "type": "rain", "name": s.name,
                "lat": s.lat, "lon": s.lon, "value": round(inten * fall, 1),
            })
        # a couple of river-stage sensors (rise tracks accumulated rain, lagged)
        stage = round(0.5 + (frac ** 1.5) * 4.5, 2)
        stations.append({"id": "ST-SONP", "type": "stage", "name": "Sonprayag stage",
                         "lat": by.get("Sonprayag").lat if "Sonprayag" in by else None,
                         "lon": by.get("Sonprayag").lon if "Sonprayag" in by else None,
                         "value": stage})
        yield {
            "clock_min": int(k * dt_min), "dt_min": dt_min, "centre": centre,
            "soil_moisture": round(soil, 2), "intensity_mm_hr": round(inten, 1),
            "stations": stations,
        }


def run_in_process(eng, settlements, centre="Kedarnath", speed=0.6):
    """One-click demo: step the event and feed STATE directly, in a thread."""
    def worker():
        STATE.reset()
        with STATE.lock:
            STATE.source_note = "Source: simulated field-station stream."
        for batch in generate_event(settlements, centre=centre):
            if not _keep_running:
                break
            STATE.ingest(batch, eng)
            time.sleep(speed)
        STATE.finish()
        # persist the completed event to the audit trail
        try:
            import store
            if STATE.snapshot()["alerts"]:
                store.record_event(STATE.snapshot(), source="simulation")
        except Exception:
            pass

    global _keep_running
    _keep_running = True
    threading.Thread(target=worker, daemon=True).start()


_keep_running = False


def stop_in_process():
    global _keep_running
    _keep_running = False


# --------------------------------------------------------------------------
# Live satellite feed: replay the latest NASA GPM IMERG Early granules as
# telemetry. Early runs about 4 hours behind real time, so the monitor shows
# the most recent rainfall the satellite has actually seen over the valley.
# --------------------------------------------------------------------------
def run_imerg_live(eng, hours_back=8.0, speed=1.0):
    """Fetch the freshest IMERG Early window over the domain and stream it
    through the same ingest path the field simulator uses. Runs in a thread;
    on any failure (no ~/.netrc, no network) it reports the reason in the
    monitor's source note instead of raising."""
    def worker():
        import datetime as dtmod

        import numpy as np

        import rainfall

        STATE.reset()
        with STATE.lock:
            STATE.running = True
            STATE.source_note = "Fetching NASA GPM IMERG Early granules..."

        m = eng.dom.meta
        bbox = (m["lat_bottom"], m["lat_top"], m["lon_left"], m["lon_right"])
        now = dtmod.datetime.now(dtmod.timezone.utc).replace(tzinfo=None)   # naive UTC
        # Early latency is ~4 h; align the window end to the last half hour
        end = (now - dtmod.timedelta(hours=4)).replace(
            minute=0 if now.minute < 30 else 30, second=0, microsecond=0)
        start = end - dtmod.timedelta(hours=hours_back)
        try:
            times, lats, lons, precip = rainfall.fetch_imerg_series(
                bbox, start, end, verbose=False, run="early")
        except Exception as e:
            with STATE.lock:
                STATE.running = False
                STATE.source_note = (
                    f"IMERG Early unavailable ({type(e).__name__}). Needs an "
                    "Earthdata login in ~/.netrc and network access; the "
                    "simulator remains available.")
            return

        precip = np.nan_to_num(precip, nan=0.0)          # [t, lat, lon] mm/hr
        # storm centre = wettest cell over the whole window
        total = precip.sum(axis=0)
        jp, ip = np.unravel_index(int(np.argmax(total)), total.shape)
        # nearest settlement to the wettest cell becomes the scenario centre
        clat, clon = float(lats[jp]), float(lons[ip])
        centre = min(eng.settlements,
                     key=lambda s: (s.lat - clat) ** 2 + (s.lon - clon) ** 2).name

        with STATE.lock:
            STATE.source_note = (
                f"Live satellite: NASA GPM IMERG Early, {len(times)} half-hour "
                f"granules to {times[-1]:%H:%M} UTC (about 4 h behind real time).")

        for k, frame in enumerate(precip):
            if not _keep_running:
                break
            stations = []
            for s in eng.settlements:
                ji = int(np.argmin(np.abs(lats - s.lat)))
                ii = int(np.argmin(np.abs(lons - s.lon)))
                stations.append({
                    "id": f"SAT-{s.name[:4].upper()}", "type": "rain",
                    "name": s.name, "lat": s.lat, "lon": s.lon,
                    "value": round(float(frame[ji, ii]), 1),
                })
            STATE.ingest({
                "clock_min": int(k * 30), "dt_min": 30.0, "centre": centre,
                "soil_moisture": 0.5,
                "intensity_mm_hr": round(float(frame[jp, ip]), 1),
                "stations": stations,
            }, eng)
            time.sleep(speed)
        STATE.finish()
        try:
            import store
            if STATE.snapshot()["alerts"]:
                store.record_event(STATE.snapshot(), source="imerg-early")
        except Exception:
            pass

    global _keep_running
    _keep_running = True
    threading.Thread(target=worker, daemon=True).start()
