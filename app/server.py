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

app = Flask(__name__, static_folder="static", static_url_path="")

print("Tarang: building the engine (terrain is cached, this is quick)...")
ENG = core.Engine()
print(f"Tarang: ready, {len(ENG.settlements)} settlements.")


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


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8081, debug=False)
