# Tarang

Flash-flood and landslide early warning for Himalayan catchments.
**SIH 2026 - Problem Statement SIH26192 - Team Prahari.**

Tarang turns observed rainfall over a mountain catchment into a per-settlement
discharge forecast: how much water is coming, when the peak arrives, and how
much warning that leaves. It models the terrain physically rather than
pattern-matching past floods, so it works on catchments with no flood record,
which is most of them.

Around that valley engine sits a response console for disaster-management
teams: a live India-wide flood and landslide watch, an alert feed, emergency
dispatch to responders and the public, and a public advisory board, in
English, Hindi and Telugu.

## Layout

```
tarang/
  tarang/              the core (no web, no UI)
    terrain.py         DEM conditioning: fill, D8 flow, accumulation, catchments
    hydrology.py       SCS curve number, Kirpich, unit hydrograph, slope stability
    routing.py         valley-scale lag-and-route between settlements
    predict.py         Domain and Settlement objects over the real DEM
    engine.py          one clean entry point: Engine().run(Scenario(...))
    glof.py            lake-burst (GLOF) source term routed down the valley
    hindcast.py        the 2013 Kedarnath hindcast
    rainfall.py        NASA GPM IMERG ingestion over GES DISC OPeNDAP
    live.py            live monitoring: streamed telemetry in, alerts out
    national.py        India-wide watch: Open-Meteo rain + soil, USGS quakes
    records.py         disaster records: GDACS, NASA EONET, curated catalogue
    dispatch.py        responder and public alerting, every attempt logged
    cap.py, report.py  CAP 1.2 alert messages and the situation-report PDF
    users.py, store.py accounts and sessions; SQLite or MySQL persistence
    service.py         the API logic shared by both servers
  app/server.py        Flask server: the full API, map-tile cache, the React build
  api/index.py         Vercel serverless function (valley-model endpoints only)
  web/                 React (Vite) console; web/dist is the prebuilt bundle
  sim/field_sim.py     a separate field-station simulator that streams telemetry
  scripts/             precompute, demo seeding, tile and land-cover fetchers
  tests/               unit tests (python -m unittest)
  data/                the Mandakini DEM, settlements, sites, records seed, pickle
```

## Run

```bash
pip install -r requirements.txt
python run.py              # starts the server and opens http://127.0.0.1:8081
```

`run.py` serves the prebuilt frontend in `web/dist`, so no npm is needed. It
reads optional settings from `secrets.env` (copy `secrets.env.example`), uses a
local MySQL if one is reachable and falls back to SQLite otherwise. Set
`TARANG_DB` to choose yourself. `python app/server.py` starts the same server
without the launcher (no browser, no `secrets.env`).

On the sign-in page, **Continue with demo access** creates and opens a demo
account. For a prepared demonstration:

```bash
python scripts/seed_demo.py           # demo account coverage + public-number responder directory
python scripts/seed_demo.py --reset   # withdraw active advisories
python sim/field_sim.py               # with the server running: stream a cloudburst to the Live Monitor
```

Email, SMS and Telegram dispatch are real only when their settings are filled
in (see `secrets.env.example`); otherwise each channel reports "not configured"
or "simulated" in the dispatch log.

### Frontend development

```bash
python app/server.py                     # API on :8081
cd web && npm ci && npm run dev          # http://127.0.0.1:5173, proxies /api and /tiles
npm run build                            # refresh web/dist, which run.py serves
```

### The engine on the command line

```bash
cd tarang
python engine.py           # one storm through the valley
python glof.py             # the Chorabari lake burst routed downstream
python hindcast.py         # 2013 Kedarnath, raw satellite vs gauge-anchored
```

The terrain products are cached (`data/terrain_cache.npz`) and the servers load
the prebuilt engine from `data/engine_mandakini.pkl`, so startup is quick and
each forecast is sub-second. `python scripts/precompute.py` rebuilds the pickle.

## Tests

```bash
python -m unittest discover -s tests
cd web && npm run check:i18n          # every language has every key
```

GitHub Actions runs both, plus a pyflakes pass and a frontend build check, on
every push.

## Live rainfall (GPM IMERG)

Tarang can run on real NASA GPM IMERG satellite rainfall instead of a synthetic
storm. It needs a free [Earthdata](https://urs.earthdata.nasa.gov) login with
the **NASA GESDISC DATA ARCHIVE** application authorized.

Put your credentials in `~/.netrc` (never committed):

```
machine urs.earthdata.nasa.gov login YOUR_USERNAME password YOUR_PASSWORD
```
```bash
chmod 600 ~/.netrc
```

Then:

```bash
cd tarang
# no login needed - synthetic storm through the real ingestion path:
python rainfall.py --demo

# real satellite rainfall for a date/time window (UTC):
python rainfall.py --start 2013-06-16T12:00 --end 2013-06-17T00:00
```

IMERG is fetched over GES DISC OPeNDAP as an ASCII subset, so there is no
`earthaccess`/`h5py`/HDF5 stack to install. The Live Monitor's satellite button
streams the latest IMERG Early window the same way.

## What works today

- The full pipeline runs on a real 1280x1280 DEM of the Mandakini valley.
- Eight settlements from Kedarnath down to Tilwara, each with its delineated
  catchment, time of concentration, and slope-stability profile.
- Valley routing: a cloudburst on the headwaters produces the correct
  downstream lead-time gradient, not eight independent lumped guesses.
- The 2013 Kedarnath hindcast: raw IMERG under-warns, the gauge-anchored storm
  raises RED at Kedarnath with about 160 minutes of lead.
- A non-rainfall trigger: a GLOF / landslide-dam burst injected at the source
  and routed downstream.
- Live monitoring from a simulated field-station stream or IMERG Early, with
  escalating alerts and an audit trail of every event.
- CAP 1.2 alert messages, a situation-report PDF, evacuation routes and a flood
  extent overlay; offline map tiles through a local caching proxy.
- National watch: live flood and landslide risk with time to act for 125 sites
  across India, refreshed every 15 minutes, weighted by five years of disaster
  records near each site.
- Accounts with a coverage area, an alert feed with browser notifications, and
  emergency dispatch with a per-channel result and a public advisory board.

## Simulated or not yet built

- Cell broadcast through NDMA SACHET and sirens are simulated: the CAP message
  is produced, the national gateway is the production integration.
- IMD gridded rainfall: the prototype uses GPM IMERG and Open-Meteo instead.
- Accounts are self-service for the prototype: roles are labels, not
  permissions. A deployment would sit behind government single sign-on.
- The Vercel serverless function covers the valley model only; accounts, the
  national watch and dispatch need the always-on server (see `DEPLOY.md`).

---

Repo maintained by [G Nandakishore Reddy](https://www.nandakishore.dev) · more projects at [nandakishore.dev](https://www.nandakishore.dev)
