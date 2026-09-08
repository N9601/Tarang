"""
Tarang - local development server.

A thin Flask wrapper over tarang/service.py, the same logic the Vercel functions
use, so local development and the deployed API behave identically. Also serves
the React build in web/dist when it exists, and the terrain image.

The engine loads from the precomputed pickle (fast); run scripts/precompute.py
first if data/engine_mandakini.pkl is missing.
"""
import os
import sys

from flask import Flask, jsonify, request, send_from_directory, Response

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import service as svc   # noqa: E402

WEB_DIST = os.path.join(ROOT, "web", "dist")
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app = Flask(__name__)

print("Tarang: loading engine (from pickle if present)...")
svc.engine()
print("Tarang: ready.")


# ---- API (mirrors api/index.py) -----------------------------------------
@app.route("/api/settlements")
def settlements():
    return jsonify(svc.settlements())


@app.route("/api/run", methods=["POST"])
def run():
    return jsonify(svc.run(request.get_json(force=True) or {}))


@app.route("/api/glof", methods=["POST"])
def glof():
    return jsonify(svc.glof(request.get_json(force=True) or {}))


@app.route("/api/hindcast", methods=["POST"])
def hindcast():
    return jsonify(svc.hindcast(request.get_json(force=True) or {}))


@app.route("/api/cap", methods=["POST"])
def cap():
    xml = svc.cap(request.get_json(force=True) or {})
    if xml is None:
        return Response("unknown settlement", status=404)
    return Response(xml, mimetype="application/xml")


# ---- live monitoring: field telemetry in, live state out ----------------
@app.route("/api/ingest", methods=["POST"])
def ingest():
    return jsonify(svc.ingest(request.get_json(force=True) or {}))


@app.route("/api/live")
def live():
    return jsonify(svc.live_state())


@app.route("/api/sim/start", methods=["POST"])
def sim_start():
    return jsonify(svc.sim_start(request.get_json(silent=True) or {}))


@app.route("/api/sim/stop", methods=["POST"])
def sim_stop():
    return jsonify(svc.sim_stop())


@app.route("/api/sim/reset", methods=["POST"])
def sim_reset():
    return jsonify(svc.sim_reset())


@app.route("/api/sim/finish", methods=["POST"])
def sim_finish():
    return jsonify(svc.sim_finish())


@app.route("/api/history")
def history():
    return jsonify(svc.history())


@app.route("/api/history/<int:eid>")
def history_detail(eid):
    return jsonify(svc.history_detail(eid))


@app.route("/api/report", methods=["POST"])
def report():
    pdf = svc.report_pdf(request.get_json(force=True) or {})
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=tarang_sitrep.pdf"})


@app.route("/api/dispatch", methods=["POST"])
def dispatch():
    d = svc.dispatch(request.get_json(force=True) or {})
    if d is None:
        return Response("unknown settlement", status=404)
    return jsonify(d)


# ---- static: the built React app, terrain image, fallback --------------
@app.route("/terrain.png")
def terrain():
    return send_from_directory(STATIC, "terrain.png")


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def spa(path):
    if path.startswith("api/"):
        return Response("not found", status=404)
    if os.path.isdir(WEB_DIST):
        full = os.path.join(WEB_DIST, path)
        if path and os.path.isfile(full):
            return send_from_directory(WEB_DIST, path)
        return send_from_directory(WEB_DIST, "index.html")
    return Response("Run the React dev server (cd web && npm run dev), or build "
                    "it (npm run build). API is live at /api/*.", mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8081, debug=False)
