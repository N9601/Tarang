"""
National watch: live flood and landslide risk for locations across India.

Where the valley engine (engine.py) does deep physics for one instrumented
catchment, this module does wide, fast triage for the whole country so a
response team sees at a glance which places are in danger, how severe, and
how much time is left to act.

Live inputs (all free, no keys, fetched every REFRESH_S seconds):
  * Open-Meteo forecast API: hourly rainfall for the past 3 days and the next
    2, plus modelled soil moisture, for every monitored site in one batched
    call. Rain that has fallen tells us what is already saturated; rain that
    is forecast tells us what is coming and when.
  * USGS earthquake feed: shocks near mountain sites in the last 72 h raise
    the landslide score (slope failures and moraine-dam bursts follow quakes).

Risk logic (documented, defensible, no black box):
  * Flood: the worst rolling 24 h rainfall in the window [now-24h, now+24h],
    scaled by terrain (mountains flood at a fraction of the rain plains
    tolerate) and antecedent soil moisture, banded against the IMD
    categories heavy (64.5 mm), very heavy (115.6 mm), extremely heavy
    (204.5 mm).
  * Landslide (slope-prone sites only): Caine's rainfall intensity-duration
    threshold I = 14.82 * D^-0.39 mm/h, evaluated over 1..72 h durations,
    adjusted for antecedent rain, soil moisture, slope class and recent
    earthquakes.
  * Time to act: walk the timeline forward from now and report the first
    hour at which the site would cross into ORANGE. Zero means the threshold
    is already exceeded.

A snapshot is cached to disk so the console still shows the last known
picture when offline, clearly labelled as cached.
"""
import json
import math
import os
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SITES_PATH = os.path.join(HERE, "..", "data", "india_sites.json")
CACHE_PATH = os.path.join(HERE, "..", "data", "national_cache.json")

REFRESH_S = 900                       # 15 minutes
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
HOURLY = "precipitation,soil_moisture_1_to_3cm"

# IMD 24 h rainfall categories (mm)
IMD_HEAVY, IMD_VERY_HEAVY, IMD_EXTREME = 64.5, 115.6, 204.5
# Terrain factor: the fraction of plain-land rainfall that produces the same
# flood hazard (steep, thin-soiled catchments respond to far less rain).
TERRAIN_F = {"mountain": 0.55, "hill": 0.70, "urban": 0.80, "coastal": 0.90,
             "plain": 1.00}
RANK = {"GREEN": 0, "YELLOW": 1, "ORANGE": 2, "RED": 3}
DURATIONS = (1, 3, 6, 12, 24, 48, 72)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _now():
    return datetime.now(timezone.utc)


def _get_json(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "Tarang/1.0 (SIH prototype)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _haversine_km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (0.5 - math.cos((lat2 - lat1) * p) / 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * (1 - math.cos((lon2 - lon1) * p)) / 2)
    return 12742 * math.asin(math.sqrt(a))


def load_sites():
    with open(SITES_PATH, encoding="utf-8") as f:
        return json.load(f)["sites"]


def caine_mm(hours):
    """Rain depth (mm) over `hours` at Caine's (1980) landslide threshold."""
    return 14.82 * hours ** 0.61


# --------------------------------------------------------------------------
# live fetches
# --------------------------------------------------------------------------
def fetch_weather(points, past_days=3, forecast_days=2):
    """Batched Open-Meteo call. points: list of (lat, lon). Returns a list of
    {times, precip, soil, elevation} in the same order."""
    out = []
    for i in range(0, len(points), 40):
        chunk = points[i:i + 40]
        q = {
            "latitude": ",".join(f"{p[0]:.4f}" for p in chunk),
            "longitude": ",".join(f"{p[1]:.4f}" for p in chunk),
            "hourly": HOURLY, "past_days": past_days,
            "forecast_days": forecast_days, "timezone": "UTC",
        }
        data = _get_json(OPEN_METEO + "?" + urllib.parse.urlencode(q))
        if isinstance(data, dict):
            data = [data]
        for d in data:
            h = d.get("hourly", {})
            out.append({
                "times": h.get("time", []),
                "precip": [x if x is not None else 0.0 for x in h.get("precipitation", [])],
                "soil": [x if x is not None else 0.25 for x in h.get("soil_moisture_1_to_3cm", [])],
                "elevation": d.get("elevation"),
            })
    return out


def fetch_quakes():
    """Significant shocks in the last 72 h: [(lat, lon, mag, place, time)]."""
    data = _get_json(USGS, timeout=30)
    cutoff = (_now() - timedelta(hours=72)).timestamp() * 1000
    out = []
    for f in data.get("features", []):
        p = f.get("properties", {})
        if p.get("time", 0) < cutoff or (p.get("mag") or 0) < 4.5:
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        out.append((lat, lon, p["mag"], p.get("place", ""), p["time"]))
    return out


# --------------------------------------------------------------------------
# risk assessment for one site
# --------------------------------------------------------------------------
def _rolling_max(arr, w, lo, hi):
    """Max sum over any window of length w that ends in (lo, hi]."""
    best = 0.0
    n = len(arr)
    for end in range(max(w, lo + 1), min(hi, n) + 1):
        s = sum(arr[end - w:end])
        if s > best:
            best = s
    return best


def assess(site, wx, quakes=(), now=None, drill=None):
    """Score one site. Returns a plain dict for the API."""
    now = now or _now()
    times = wx["times"]
    precip = list(wx["precip"])
    soil = wx["soil"]
    if not times:
        return {**site, "band": "GREEN", "score": 0, "hazards": [],
                "note": "no data"}

    # index of the current hour
    now_key = now.strftime("%Y-%m-%dT%H:00")
    idx = next((i for i, t in enumerate(times) if t >= now_key), len(times) - 1)

    # drill: inject a synthetic burst starting next hour (for demonstrations)
    if drill:
        for k in range(drill.get("hours", 4)):
            j = idx + 1 + k
            if j < len(precip):
                precip[j] += drill.get("mm_hr", 30.0)

    f = TERRAIN_F.get(site.get("terrain", "plain"), 1.0)
    sm = soil[idx] if idx < len(soil) else 0.25
    soil_f = 1.2 if sm >= 0.35 else (0.85 if sm < 0.15 else 1.0)
    # propensity: places that failed before fail again. Each recorded disaster
    # within 30 km in the last five years eases the thresholds by 5 % (cap 25 %).
    hist_n = int(site.get("hist_n", 0) or 0)
    hist_f = 1.0 + 0.05 * min(hist_n, 5)

    past = precip[:idx]
    rain_1h = precip[idx - 1] if idx >= 1 else 0.0
    rain_6h = sum(past[-6:])
    rain_24h = sum(past[-24:])
    rain_72h = sum(past[-72:])
    fut = precip[idx:]
    fc_6h, fc_24h, fc_48h = sum(fut[:6]), sum(fut[:24]), sum(fut[:48])
    peak_int = max(fut[:24]) if fut else 0.0
    peak_at = times[idx + fut[:24].index(peak_int)] if fut and peak_int > 0 else None

    # ---- flood: worst 24 h window from 24 h ago to 24 h ahead
    r24 = _rolling_max(precip, 24, idx - 1, idx + 24)
    flood_eff = r24 * soil_f * hist_f / f
    if flood_eff >= IMD_EXTREME:
        fband = "RED"
    elif flood_eff >= IMD_VERY_HEAVY:
        fband = "ORANGE"
    elif flood_eff >= IMD_HEAVY:
        fband = "YELLOW"
    else:
        fband = "GREEN"
    fscore = min(100.0, 100.0 * flood_eff / 250.0)

    # ---- landslide (slope-prone sites only)
    lband, lscore, lratio, notes = "GREEN", 0.0, 0.0, []
    ls_mult = 1.0              # antecedent rain, soil, history, slope, earthquake
    if site.get("ls"):
        ratio = 0.0
        for D in DURATIONS:
            ratio = max(ratio, _rolling_max(precip, D, idx - 1, idx + 24) / caine_mm(D))
        if rain_72h > 100:
            ls_mult *= 1.15
            notes.append("72 h antecedent rain above 100 mm")
        ls_mult *= soil_f * hist_f
        slope = site.get("slope", 20)
        ls_mult *= 1.15 if slope >= 30 else (1.05 if slope >= 25 else (0.8 if slope < 15 else 1.0))
        for (qlat, qlon, mag, place, _t) in quakes:
            d = _haversine_km(site["lat"], site["lon"], qlat, qlon)
            if d <= 150:
                ls_mult *= 1.3
                notes.append(f"M{mag:.1f} earthquake {d:.0f} km away in the last 72 h ({place})")
                break
        ratio *= ls_mult
        lratio = ratio
        if ratio >= 1.5:
            lband = "RED"
        elif ratio >= 1.0:
            lband = "ORANGE"
        elif ratio >= 0.6:
            lband = "YELLOW"
        lscore = min(100.0, ratio * 60.0)

    band = fband if RANK[fband] >= RANK[lband] else lband
    hazards = []
    if RANK[fband] >= 1:
        hazards.append("flood")
    if RANK[lband] >= 1:
        hazards.append("landslide")
    score = max(fscore, lscore)

    # ---- time to act: hours from now until the site first crosses into ORANGE,
    # judged with the same factors as the bands above. Zero means the rain that
    # has already fallen is past the threshold; a crossing that is only
    # forecast reports the hours until it arrives, not "now".
    def crosses(end):
        if sum(precip[max(0, end - 24):end]) * soil_f * hist_f / f >= IMD_VERY_HEAVY:
            return True
        return bool(site.get("ls")) and any(
            sum(precip[max(0, end - D):end]) / caine_mm(D) * ls_mult >= 1.0
            for D in DURATIONS)

    tta = next((h for h in range(0, min(48, len(precip) - idx + 1)) if crosses(idx + h)),
               None)

    if soil_f > 1:
        notes.append("soil already saturated")
    if hist_n:
        notes.append(f"{hist_n} recorded disaster{'s' if hist_n != 1 else ''} within 30 km since {_now().year - 5}")
    if drill:
        notes.append("DRILL: synthetic burst injected")

    return {
        **site,
        "band": band, "score": round(score, 1), "hazards": hazards,
        "flood_band": fband, "landslide_band": lband,
        "rain_1h": round(rain_1h, 1), "rain_6h": round(rain_6h, 1),
        "rain_24h": round(rain_24h, 1), "rain_72h": round(rain_72h, 1),
        "fc_6h": round(fc_6h, 1), "fc_24h": round(fc_24h, 1), "fc_48h": round(fc_48h, 1),
        "peak_mm_hr": round(peak_int, 1), "peak_at": peak_at,
        "worst_24h": round(r24, 1), "soil": round(sm, 3),
        "ls_ratio": round(lratio, 2),
        "history_n": hist_n, "history_factor": round(hist_f, 2),
        "time_to_act_h": tta,
        "people_at_risk": site.get("pop", 0) if RANK[band] >= 2 else 0,
        "notes": notes,
        "drill": bool(drill),
    }


# --------------------------------------------------------------------------
# the watch: refresh loop, snapshot, alerts
# --------------------------------------------------------------------------
class Watch:
    def __init__(self):
        self.lock = threading.Lock()
        self.sites = load_sites()
        self.weather = {}                 # site id -> wx series
        self.quakes = []
        self.snapshot = None
        self.status = "starting"
        self.updated = None
        self.drills = {}                  # site id -> drill params
        self._prev_band = {}
        self._on_alert = None             # callback(alert dict)
        self._load_cache()

    # ---- persistence of the last good fetch
    def _load_cache(self):
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                c = json.load(f)
            self.weather = c.get("weather", {})
            self.quakes = [tuple(q) for q in c.get("quakes", [])]
            self.updated = c.get("updated")
            self.status = "cached"
        except Exception:
            pass

    def _save_cache(self):
        try:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump({"weather": self.weather, "quakes": self.quakes,
                           "updated": self.updated}, f)
        except Exception:
            pass

    # ---- fetch everything once
    def refresh(self):
        try:
            wx = fetch_weather([(s["lat"], s["lon"]) for s in self.sites])
            with self.lock:
                self.weather = {s["id"]: w for s, w in zip(self.sites, wx)}
                self.updated = _now().isoformat(timespec="seconds")
                self.status = "live"
        except Exception as e:
            with self.lock:
                self.status = f"cached ({type(e).__name__})" if self.weather else f"offline ({type(e).__name__})"
        try:
            q = fetch_quakes()
            with self.lock:
                self.quakes = q
        except Exception:
            pass
        self._save_cache()
        self.evaluate()

    # ---- score all sites from whatever data we hold
    def evaluate(self):
        now = _now()
        with self.lock:
            weather = dict(self.weather)
            quakes = list(self.quakes)
            drills = dict(self.drills)
        from records import RECORDS
        rows = []
        for s in self.sites:
            wx = weather.get(s["id"])
            s = {**s, "hist_n": len(RECORDS.nearby(s["lat"], s["lon"], 30))}
            if not wx:
                rows.append({**s, "band": "GREEN", "score": 0, "hazards": [],
                             "notes": ["no data"], "time_to_act_h": None,
                             "people_at_risk": 0, "history_n": s["hist_n"]})
                continue
            rows.append(assess(s, wx, quakes, now, drills.get(s["id"])))
        rows.sort(key=lambda r: (-RANK[r["band"]], -r["score"]))

        new_alerts = []
        for r in rows:
            prev = self._prev_band.get(r["id"], "GREEN")
            if RANK[r["band"]] >= 2 and RANK[r["band"]] > RANK[prev]:
                new_alerts.append(self._alert_from(r))
            self._prev_band[r["id"]] = r["band"]

        summary = {
            "red": sum(1 for r in rows if r["band"] == "RED"),
            "orange": sum(1 for r in rows if r["band"] == "ORANGE"),
            "yellow": sum(1 for r in rows if r["band"] == "YELLOW"),
            "people_at_risk": sum(r["people_at_risk"] for r in rows),
            "sites": len(rows),
        }
        with self.lock:
            self.snapshot = {
                "updated": self.updated, "status": self.status,
                "next_refresh_s": REFRESH_S, "summary": summary,
                "quakes": [{"lat": q[0], "lon": q[1], "mag": q[2], "place": q[3]}
                           for q in quakes],
                "sites": rows,
                "records_updated": RECORDS.updated, "records_status": RECORDS.status,
                "sources": [
                    "Open-Meteo hourly rainfall and soil moisture (live)",
                    "USGS earthquake feed (live)",
                    "GDACS + NASA EONET disaster records (live) with curated catalogue",
                    "IMD rainfall categories; Caine (1980) landslide threshold",
                ],
            }
        if self._on_alert:
            for a in new_alerts:
                try:
                    self._on_alert(a)
                except Exception:
                    pass
        return new_alerts

    def _alert_from(self, r):
        haz = " and ".join(r["hazards"]) or "flood"
        tta = r.get("time_to_act_h")
        when = ("threshold already exceeded" if tta == 0 else
                f"about {tta} h to act" if tta else "watch")
        text = (f"{r['band']} {haz} alert for {r['name']}, {r['district']} "
                f"({r['state']}): worst 24 h rain {r.get('worst_24h', 0)} mm, "
                f"{when}. Population {r.get('pop', 0):,}."
                + (" DRILL." if r.get("drill") else ""))
        return {
            "site_id": r["id"], "name": r["name"], "state": r["state"],
            "district": r["district"], "band": r["band"], "hazard": haz,
            "score": r["score"], "time_to_act_h": tta, "pop": r.get("pop", 0),
            "lat": r["lat"], "lon": r["lon"], "text": text,
            "drill": bool(r.get("drill")),
        }

    # ---- drills (demo): inject a burst at one site, or clear it
    def drill(self, site_id, mm_hr=30.0, hours=4):
        with self.lock:
            self.drills[site_id] = {"mm_hr": float(mm_hr), "hours": int(hours)}
        return self.evaluate()

    def clear_drill(self, site_id=None):
        with self.lock:
            if site_id:
                self.drills.pop(site_id, None)
            else:
                self.drills.clear()
            # allow re-alerting once the drill ends
            for sid in ([site_id] if site_id else list(self._prev_band)):
                self._prev_band.pop(sid, None)
        return self.evaluate()

    def site_series(self, site_id):
        with self.lock:
            wx = self.weather.get(site_id)
            drill = self.drills.get(site_id)
        if not wx:
            return None
        precip = list(wx["precip"])
        if drill:
            now_key = _now().strftime("%Y-%m-%dT%H:00")
            idx = next((i for i, t in enumerate(wx["times"]) if t >= now_key), 0)
            for k in range(drill["hours"]):
                if idx + 1 + k < len(precip):
                    precip[idx + 1 + k] += drill["mm_hr"]
        return {"times": wx["times"], "precip": precip, "soil": wx["soil"],
                "now": _now().strftime("%Y-%m-%dT%H:00")}

    def get(self):
        if self.snapshot is None:
            self.evaluate()
        with self.lock:
            return self.snapshot

    # ---- background loop
    def start(self):
        def loop():
            while True:
                self.refresh()
                time.sleep(REFRESH_S)
        threading.Thread(target=loop, daemon=True).start()


WATCH = Watch()


# --------------------------------------------------------------------------
# any location in India: geocode, fetch, assess on the fly
# --------------------------------------------------------------------------
def locate(query=None, lat=None, lon=None):
    """Assess an arbitrary place. Returns the assessment plus the series."""
    name = query
    if lat is None or lon is None:
        if not query:
            raise ValueError("query or lat/lon required")
        g = _get_json(GEOCODE + "?" + urllib.parse.urlencode(
            {"name": query, "count": 5, "language": "en", "format": "json"}))
        hits = [h for h in g.get("results", []) if h.get("country_code") == "IN"] \
            or g.get("results", [])
        if not hits:
            return None
        h = hits[0]
        lat, lon = h["latitude"], h["longitude"]
        name = h.get("name", query)
        admin = ", ".join(x for x in (h.get("admin2"), h.get("admin1")) if x)
    else:
        # query-string coordinates arrive as text; the label below formats them
        lat, lon = float(lat), float(lon)
        admin = ""
    wx = fetch_weather([(float(lat), float(lon))])[0]
    elev = wx.get("elevation") or 0
    terrain = "mountain" if elev > 1500 else ("hill" if elev > 600 else "plain")
    from records import RECORDS
    hist = RECORDS.nearby(float(lat), float(lon), 30)
    site = {"id": "adhoc", "name": name or f"{lat:.3f}, {lon:.3f}",
            "state": admin, "district": "", "lat": float(lat), "lon": float(lon),
            "pop": 0, "terrain": terrain, "slope": 25 if terrain != "plain" else 3,
            "ls": 1 if terrain != "plain" else 0, "elevation_m": elev,
            "hist_n": len(hist)}
    with WATCH.lock:
        quakes = list(WATCH.quakes)
    r = assess(site, wx, quakes)
    r["series"] = {"times": wx["times"], "precip": wx["precip"], "soil": wx["soil"],
                   "now": _now().strftime("%Y-%m-%dT%H:00")}
    r["history"] = hist
    return r
