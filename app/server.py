"""
Tarang - minimal web backend.

A thin Flask layer over the engine. Two endpoints:

  GET  /                 the dashboard (static single page)
  GET  /api/settlements  the settlements and their catchments (loaded once)
  POST /api/run          run one storm scenario, return per-settlement warnings

The engine is built once at startup, so every /api/run is sub-second. Nothing
here does modelling; it only marshals the core engine to and from JSON.
"""
import os
import sys

from flask import Flask, jsonify, request, send_from_directory

# the core lives one level up, in tarang/
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import engine as core   # noqa: E402
import numpy as np       # noqa: E402
import terrain as terr   # noqa: E402
import cap as capmod     # noqa: E402
from flask import Response  # noqa: E402

app = Flask(__name__, static_folder="static", static_url_path="")

print("Tarang: building the engine (terrain is cached, this is quick)...")
ENG = core.Engine()
print(f"Tarang: ready, {len(ENG.settlements)} settlements.")

TERRAIN_PNG = os.path.join(app.static_folder, "terrain.png")


def _render_terrain(max_px=760):
    """Render the DEM once as a tinted hillshade PNG for the map background.

    Offline by design: the map is this image plus markers the browser places by
    lat/lon, so there is no tile server and nothing external to load.
    """
    from PIL import Image
    dom = ENG.dom
    hs = terr.hillshade(dom.dem, dom.mpp)                 # 0..1 shading
    dem = dom.dem
    # elevation tint: low green -> high white, modulated by hillshade
    lo, hi = np.percentile(dem, 2), np.percentile(dem, 98)
    t = np.clip((dem - lo) / max(hi - lo, 1e-6), 0, 1)
    r = (90 + t * 150)
    g = (110 + t * 120)
    b = (90 + t * 150)
    shade = 0.35 + 0.65 * hs
    rgb = np.dstack([r, g, b]) * shade[..., None]
    img = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"), "RGB")
    h, w = dem.shape
    scale = min(max_px / w, max_px / h)
    img = img.resize((int(w * scale), int(h * scale)), Image.BILINEAR)
    img.save(TERRAIN_PNG)
    print(f"Tarang: terrain map rendered ({img.size[0]}x{img.size[1]}).")


if not os.path.exists(TERRAIN_PNG):
    _render_terrain()


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/settlements")
def settlements():
    return jsonify({
        "domain": ENG.dom.meta,
        "settlements": ENG.settlement_summaries(),
    })


@app.route("/api/run", methods=["POST"])
def run():
    body = request.get_json(force=True) or {}
    sc = core.Scenario(
        total_mm=float(body.get("total_mm", 100)),
        duration_min=float(body.get("duration_min", 60)),
        radius_km=float(body.get("radius_km", 8)),
        centre=body.get("centre") or None,
        soil_moisture=float(body.get("soil_moisture", 0.5)),
    )
    return jsonify(ENG.run(sc))


@app.route("/api/cap", methods=["POST"])
def cap():
    """Return the CAP alert XML SACHET would broadcast for one settlement.

    The body is a per-settlement warning (name, alert, peak, lead) plus the
    scenario label; geography comes from the engine, not the client.
    """
    body = request.get_json(force=True) or {}
    name = body.get("settlement")
    s = next((x for x in ENG.settlements if x.name == name), None)
    if s is None:
        return Response("unknown settlement", status=404)
    xml = capmod.build_cap(
        s.name, s.lat, s.lon, s.population, body,
        body.get("scenario_label", ""))
    return Response(xml, mimetype="application/xml")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8081, debug=False)
