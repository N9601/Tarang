# Deploying Tarang

There are two ways to host it, and they do not cover the same ground.

- **The full console** (accounts, national watch, alerts, dispatch, public
  advisories, live monitor, history, situation reports, map tiles) runs on the
  Flask server, `app/server.py`, on an always-on host with a writable `data/`
  directory or a MySQL database. `python run.py` is the one-command version.
- **The Vercel deploy** below serves the React build plus a serverless function
  for the valley model only: `settlements`, `run`, `glof`, `hindcast` and
  `cap`. Every other `/api/*` route the console calls is not implemented there.

## Running the full console

```bash
pip install -r requirements.txt
cp secrets.env.example secrets.env      # optional: SMTP, SMS, Telegram, TARANG_DB
python run.py                           # http://127.0.0.1:8081
```

The server binds to 127.0.0.1. Put a reverse proxy with TLS in front of it to
expose it, and set `TARANG_DB=mysql://user:pass@host/tarang` (with
`pip install pymysql`) for MySQL instead of the SQLite file in `data/`.

## Vercel architecture

```
web/            React (Vite) frontend  -> built to static, served by Vercel
api/index.py    Python serverless function -> the valley-model /api/* routes
tarang/         the engine, imported by the function
data/*.pkl      the precomputed engine, loaded at cold start (~0.6 s)
vercel.json     wires the two together
```

The function imports the shared service layer, which also opens the SQLite
store under `data/` and starts the national-watch refresh threads at import.
A read-only serverless filesystem does not allow the former, so treat this
deploy as a preview of the valley model, not as the console.

Why a precomputed pickle: building the domain and routing network takes ~14 s,
which would time out a serverless request. `scripts/precompute.py` does that
once at build time and writes `data/engine_mandakini.pkl`; each cold start just
loads it. The forecast itself is ~150 ms.

## One-time deploy

```bash
npm install -g vercel      # the Vercel CLI
cd tarang                  # the repo root (this folder)
vercel                     # log in, link the project, first deploy (preview)
vercel --prod              # promote to production
```

Vercel reads `vercel.json`: it builds the frontend (`cd web && npm install &&
npm run build`), serves `web/dist`, and deploys `api/index.py` as a Python
function with `tarang/` and the pickle bundled in.

No environment variables are needed for the valley endpoints. The 2013
hindcast runs from the cached rainfall in the repo; live GPM ingestion is a
local/dev feature only (it needs a personal Earthdata login and is not part of
the serverless API).

## If the DEM or settlements change

Regenerate the precomputed artifacts, then redeploy:

```bash
python3 scripts/precompute.py    # rebuilds data/engine_mandakini.pkl + terrain.png
git add data/engine_mandakini.pkl web/public/terrain.png && git commit -m "precompute"
vercel --prod
```

## Local development

```bash
# 1. backend (serves /api/* from the pickle, and web/dist if built)
python3 app/server.py            # http://127.0.0.1:8081

# 2. frontend with hot reload (proxies /api to the backend)
cd web && npm install && npm run dev     # http://127.0.0.1:5173
```

Open the Vite dev URL for live editing, or the Flask URL to see the built app.

## Notes on limits

- The Python function bundle is the packages in `requirements.txt` (numpy,
  Flask, reportlab, Pillow, requests) + the engine + a 65 MB pickle, under
  Vercel's 250 MB limit.
- `maxDuration` is set to 30 s in `vercel.json`; a warm forecast is ~150 ms and
  a cold start ~1 s, so this is only headroom.
