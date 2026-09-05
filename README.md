# Tarang

Flash-flood and landslide early warning for Himalayan catchments.
**SIH 2026 - Problem Statement SIH26192 - Team Prahari.**

Tarang turns observed rainfall over a mountain catchment into a per-settlement
discharge forecast: how much water is coming, when the peak arrives, and how
much warning that leaves. It models the terrain physically rather than
pattern-matching past floods, so it works on catchments with no flood record,
which is most of them.

## Layout

```
tarang/
  tarang/            the core engine (no web, no UI)
    terrain.py       DEM conditioning: fill, D8 flow, accumulation, catchments
    hydrology.py     SCS curve number, Kirpich, unit hydrograph, slope stability
    routing.py       valley-scale lag-and-route between settlements
    predict.py       Domain and Settlement objects over the real DEM
    engine.py        one clean entry point: Engine().run(Scenario(...))
  data/              the Mandakini DEM, metadata, settlement list, terrain cache
  app/
    server.py        minimal Flask backend (3 endpoints)
    static/index.html  single-page dashboard
```

## Run

```bash
pip install -r requirements.txt

# core engine on the command line
cd tarang && python engine.py

# the dashboard
python app/server.py       # then open http://127.0.0.1:8081
```

The terrain products are cached (`data/terrain_cache.npz`), so startup is quick
and each forecast is sub-second.

## What works today

- The full pipeline runs on a real 1280x1280 DEM of the Mandakini valley.
- Eight settlements from Kedarnath down to Tilwara, each with its delineated
  catchment, time of concentration, and slope-stability profile.
- Valley routing: a cloudburst on the headwaters produces the correct
  downstream lead-time gradient, not eight independent lumped guesses.
- A minimal dashboard: set a storm (depth, duration, centre, antecedent soil
  moisture) and see per-settlement alert bands, peak discharge, lead time, and
  the discharge hydrograph.

## Not yet built

- Live rainfall ingestion (IMD gridded / NASA GPM IMERG).
- The 2013 Kedarnath hindcast for calibration.
- Alert delivery via NDMA SACHET.
- A non-rainfall trigger path (GLOF / landslide-dam burst), prompted by the
  August 2026 Trishuli disaster; the routing half is trigger-agnostic already.
