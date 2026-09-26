"""
Disaster records: what has actually happened, where, in the last five years.

Two live feeds refreshed daily, merged with a curated catalogue:
  * GDACS (Global Disaster Alert and Coordination System, EU-JRC/UN): flood
    events for India with coordinates, dates and alert level.
  * NASA EONET: flood and landslide events with point geometry.
  * Curated catalogue (data/india_disasters_seed.json): the major landslides,
    cloudbursts, GLOFs and floods of 2021 onward that the automated feeds miss,
    with death tolls from official releases.

Records feed the national watch two ways: a location with several disasters
nearby in the last five years gets a higher propensity (thresholds are eased),
and every site card shows the responder what happened here before.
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
SEED_PATH = os.path.join(HERE, "..", "data", "india_disasters_seed.json")
SITES_PATH = os.path.join(HERE, "..", "data", "india_sites.json")
CACHE_PATH = os.path.join(HERE, "..", "data", "records_cache.json")

REFRESH_S = 6 * 3600                       # feeds change slowly; four times a day
YEARS = 5
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Tarang/1.0 (SIH prototype)"

GDACS = ("https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?"
         "eventlist=FL&country=India&fromDate={frm}&toDate={to}&alertlevel=Green;Orange;Red")
EONET = ("https://eonet.gsfc.nasa.gov/api/v3/events?category=floods,landslides"
         "&status=all&days={days}&limit=2000")

TYPE_LABEL = {"flood": "Flood", "flash_flood": "Flash flood", "cloudburst": "Cloudburst",
              "landslide": "Landslide", "glof": "Lake outburst (GLOF)"}


def _now():
    return datetime.now(timezone.utc)


def _get_json(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (0.5 - math.cos((lat2 - lat1) * p) / 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * (1 - math.cos((lon2 - lon1) * p)) / 2)
    return 12742 * math.asin(math.sqrt(a))


def _in_india_box(lat, lon):
    return 6.0 <= lat <= 37.5 and 68.0 <= lon <= 97.5


# --------------------------------------------------------------------------
class Records:
    def __init__(self):
        self.lock = threading.Lock()
        with open(SITES_PATH, encoding="utf-8") as f:
            self.sites = json.load(f)["sites"]
        with open(SEED_PATH, encoding="utf-8") as f:
            self.seed = json.load(f)["events"]
        self.live = []                     # events from feeds (raw, normalised)
        self.updated = None
        self.status = "seed only"
        self.events = []
        self._load_cache()
        self._merge()

    # ---- state/district by nearest monitored site (feeds give points only)
    def _place(self, lat, lon):
        best, bd = None, 1e9
        for s in self.sites:
            d = _km(lat, lon, s["lat"], s["lon"])
            if d < bd:
                best, bd = s, d
        if best and bd <= 200:
            return best["state"], (best["district"] if bd <= 40 else "")
        return "", ""

    # ---- feeds
    def _fetch_gdacs(self):
        frm = (_now() - timedelta(days=365 * YEARS)).strftime("%Y-%m-%d")
        d = _get_json(GDACS.format(frm=frm, to=_now().strftime("%Y-%m-%d")))
        out = []
        for f in d.get("features", []):
            p = f.get("properties", {})
            lon, lat = f["geometry"]["coordinates"][:2]
            if not _in_india_box(lat, lon):
                continue
            state, district = self._place(lat, lon)
            out.append({
                "id": f"gdacs-{p.get('eventid')}", "source": "GDACS", "type": "flood",
                "title": (p.get("name") or "Flood in India").replace("Flood in India", "Flood event"),
                "date": (p.get("fromdate") or "")[:10], "end": (p.get("todate") or "")[:10],
                "lat": round(lat, 4), "lon": round(lon, 4), "state": state, "district": district,
                "deaths": None, "severity": p.get("alertlevel"),
                "url": p.get("url", {}).get("report") if isinstance(p.get("url"), dict) else None,
                "note": (p.get("severitydata") or {}).get("severitytext") or "",
            })
        return out

    def _fetch_eonet(self):
        d = _get_json(EONET.format(days=365 * YEARS + 30))
        out = []
        for e in d.get("events", []):
            if "India" not in e.get("title", ""):
                continue
            g = next((g for g in e.get("geometry", []) if g.get("type") == "Point"), None)
            if not g:
                continue
            lon, lat = g["coordinates"][:2]
            if not _in_india_box(lat, lon):
                continue
            cat = e["categories"][0]["id"] if e.get("categories") else "floods"
            state, district = self._place(lat, lon)
            out.append({
                "id": f"eonet-{e['id']}", "source": "NASA EONET",
                "type": "landslide" if cat == "landslides" else "flood",
                "title": e["title"].replace("Flood in India", "Flood event").split(" 1")[0],
                "date": g["date"][:10], "end": (e.get("closed") or "")[:10],
                "lat": round(lat, 4), "lon": round(lon, 4), "state": state, "district": district,
                "deaths": None, "severity": None,
                "url": (e.get("sources") or [{}])[0].get("url"), "note": "",
            })
        return out

    # ---- merge, dedupe, sort
    def _merge(self):
        cutoff = f"{_now().year - YEARS}-01-01"
        seen = []
        merged = []

        def near_dup(ev):
            for o in seen:
                if abs((datetime.fromisoformat(ev["date"]) - datetime.fromisoformat(o["date"])).days) <= 3 \
                        and _km(ev["lat"], ev["lon"], o["lat"], o["lon"]) <= 50 \
                        and o["type"] == ev["type"]:
                    return True
            return False

        for ev in self.seed:
            e = {"source": "curated", "severity": None, "url": None, "end": "", **ev}
            if e["date"] >= cutoff:
                merged.append(e); seen.append(e)
        for ev in sorted(self.live, key=lambda x: x["source"] != "GDACS"):
            if ev["date"] >= cutoff and ev["date"] and not near_dup(ev):
                merged.append(ev); seen.append(ev)
        merged.sort(key=lambda e: e["date"], reverse=True)
        with self.lock:
            self.events = merged

    def _load_cache(self):
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                c = json.load(f)
            self.live = c.get("live", [])
            self.updated = c.get("updated")
            self.status = "cached"
        except Exception:
            pass

    def _save_cache(self):
        try:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump({"live": self.live, "updated": self.updated}, f)
        except Exception:
            pass

    def refresh(self):
        live, ok, errs = [], [], []
        for name, fn in (("GDACS", self._fetch_gdacs), ("NASA EONET", self._fetch_eonet)):
            try:
                live += fn(); ok.append(name)
            except Exception as e:
                errs.append(f"{name} {type(e).__name__}")
        if live:
            with self.lock:
                self.live = live
                self.updated = _now().isoformat(timespec="seconds")
            self.status = "live (" + ", ".join(ok) + ")" + (f"; failed: {', '.join(errs)}" if errs else "")
            self._save_cache()
        else:
            self.status = ("cached" if self.live else "seed only") + f" ({'; '.join(errs)})"
        self._merge()

    def start(self):
        def loop():
            while True:
                self.refresh()
                time.sleep(REFRESH_S)
        threading.Thread(target=loop, daemon=True).start()

    # ---- queries
    def nearby(self, lat, lon, km=30.0):
        with self.lock:
            evs = list(self.events)
        out = []
        for e in evs:
            d = _km(lat, lon, e["lat"], e["lon"])
            if d <= km:
                out.append({**e, "distance_km": round(d, 1)})
        return out

    def get(self):
        with self.lock:
            evs = list(self.events)
        by_year, by_type, by_state = {}, {}, {}
        deaths = 0
        for e in evs:
            by_year[e["date"][:4]] = by_year.get(e["date"][:4], 0) + 1
            by_type[e["type"]] = by_type.get(e["type"], 0) + 1
            if e.get("state"):
                by_state[e["state"]] = by_state.get(e["state"], 0) + 1
            deaths += e.get("deaths") or 0
        return {
            "updated": self.updated, "status": self.status, "years": YEARS,
            "count": len(evs), "deaths": deaths,
            "by_year": dict(sorted(by_year.items())), "by_type": by_type,
            "by_state": dict(sorted(by_state.items(), key=lambda kv: -kv[1])),
            "type_labels": TYPE_LABEL,
            "sources": ["GDACS flood alerts (live)", "NASA EONET events (live)",
                        "Curated NDMA/press catalogue of major events since 2021"],
            "events": evs,
        }

    def recent(self, n=8):
        with self.lock:
            return [{k: e.get(k) for k in ("id", "date", "type", "title", "state", "deaths", "source")}
                    for e in self.events[:n]]


RECORDS = Records()
