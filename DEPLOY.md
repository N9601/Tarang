# Deploying Tarang

Full stack: a React (Vite) frontend and a Python serverless API, on one Vercel
deploy. No server to manage, no database.

## Architecture

```
web/            React (Vite) frontend  -> built to static, served by Vercel
api/index.py    Python serverless function (stdlib + numpy) -> all /api/* routes
tarang/         the engine, imported by the function
data/*.pkl      the precomputed engine, loaded at cold start (~0.6 s)
vercel.json     wires the two together
```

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

No environment variables are needed. The 2013 hindcast runs from the cached
rainfall in the repo; live GPM ingestion is a local/dev feature only (it needs a
personal Earthdata login and is not part of the serverless API).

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

- The Python function bundle is numpy (~40 MB) + the engine + a 65 MB pickle,
  well under Vercel's 250 MB limit.
- `maxDuration` is set to 30 s in `vercel.json`; a warm forecast is ~150 ms and
  a cold start ~1 s, so this is only headroom.
