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


# ---- accounts + session guard -------------------------------------------
def _token():
    # header only: a token in the query string would end up in access logs,
    # browser history and Referer headers
    h = request.headers.get("Authorization", "")
    if h.startswith("Bearer "):
        return h[7:].strip()
    return None


def _user():
    return svc.auth_me(_token())


@app.before_request
def guard():
    """Protected API surface: the national watch and alert feed need a session."""
    p = request.path
    if (p.startswith("/api/national") or p.startswith("/api/alerts") or
            p.startswith("/api/dispatch") or p.startswith("/api/contacts") or
            p.startswith("/api/notifications") or p.startswith("/api/advisories")):
        if _user() is None:
            return jsonify({"error": "sign in required"}), 401


@app.route("/api/auth/signup", methods=["POST"])
def auth_signup():
    res, err = svc.auth_signup(request.get_json(force=True) or {})
    if err:
        return jsonify({"error": err}), 400
    return jsonify(res)


@app.route("/api/auth/login", methods=["POST"])
def auth_login():
    res, err = svc.auth_login(request.get_json(force=True) or {})
    if err:
        return jsonify({"error": err}), 401
    return jsonify(res)


@app.route("/api/auth/me")
def auth_me():
    u = _user()
    if u is None:
        return jsonify({"error": "sign in required"}), 401
    return jsonify({"user": u})


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    svc.auth_logout(_token())
    return jsonify({"ok": True})


@app.route("/api/auth/roles")
def auth_roles():
    return jsonify({"roles": svc.auth_roles()})


@app.route("/api/auth/profile", methods=["POST"])
def auth_profile():
    u = svc.auth_profile(_token(), request.get_json(force=True) or {})
    if u is None:
        return jsonify({"error": "sign in required"}), 401
    return jsonify({"user": u})


# ---- emergency dispatch, directory, notifications, public advisories ------
@app.route("/api/dispatch/preview", methods=["POST"])
def dispatch_preview():
    d = svc.dispatch_preview(request.get_json(force=True) or {})
    return (jsonify(d) if d else (jsonify({"error": "unknown target"}), 404))


@app.route("/api/dispatch/send", methods=["POST"])
def dispatch_send():
    d = svc.dispatch_send(request.get_json(force=True) or {}, _user())
    return (jsonify(d) if d else (jsonify({"error": "unknown target"}), 404))


@app.route("/api/dispatch/log")
def dispatch_log():
    return jsonify(svc.dispatch_log())


@app.route("/api/contacts")
def contacts_list():
    return jsonify(svc.contacts_list(request.args.get("state")))


@app.route("/api/contacts", methods=["POST"])
def contacts_add():
    return jsonify(svc.contacts_add(request.get_json(force=True) or {}, _user()))


@app.route("/api/contacts/<int:cid>", methods=["DELETE"])
def contacts_delete(cid):
    return jsonify(svc.contacts_delete(cid))


@app.route("/api/notifications")
def notifications():
    return jsonify(svc.notifications(_user(), request.args.get("after", 0, type=int)))


@app.route("/api/notifications/<int:nid>/read", methods=["POST"])
def notification_read(nid):
    return jsonify(svc.notification_read(_user(), nid))


@app.route("/api/public/advisories")
def public_advisories():
    return jsonify(svc.public_advisories())


@app.route("/api/advisories/<int:aid>/withdraw", methods=["POST"])
def advisory_withdraw(aid):
    return jsonify(svc.advisory_withdraw(aid))


# ---- national watch + alerts ---------------------------------------------
@app.route("/api/national")
def national():
    return jsonify(svc.national())


@app.route("/api/national/site/<site_id>")
def national_site(site_id):
    d = svc.national_site(site_id)
    if d is None:
        return jsonify({"error": "unknown site"}), 404
    return jsonify(d)


@app.route("/api/national/refresh", methods=["POST"])
def national_refresh():
    return jsonify(svc.national_refresh())


@app.route("/api/national/drill", methods=["POST"])
def national_drill():
    return jsonify(svc.national_drill(request.get_json(silent=True) or {}))


@app.route("/api/national/locate")
def national_locate():
    try:
        d = svc.national_locate({"q": request.args.get("q"),
                                 "lat": request.args.get("lat"),
                                 "lon": request.args.get("lon")})
    except Exception as e:
        return jsonify({"error": f"lookup failed ({type(e).__name__})"}), 502
    if d is None:
        return jsonify({"error": "place not found"}), 404
    return jsonify(d)


@app.route("/api/national/records")
def national_records():
    return jsonify(svc.records())


@app.route("/api/national/records/refresh", methods=["POST"])
def national_records_refresh():
    return jsonify(svc.records_refresh())


@app.route("/api/public/summary")
def public_summary():
    return jsonify(svc.public_summary())


@app.route("/api/alerts")
def alerts():
    return jsonify(svc.alerts(request.args.get("after", 0, type=int),
                              request.args.get("limit", 100, type=int)))


@app.route("/api/alerts/<int:aid>/ack", methods=["POST"])
def alert_ack(aid):
    u = _user()
    return jsonify(svc.alert_ack(aid, u["name"] if u else "unknown"))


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


@app.route("/api/sim/start_imerg", methods=["POST"])
def sim_start_imerg():
    return jsonify(svc.sim_start_imerg(request.get_json(silent=True) or {}))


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


@app.route("/api/evacuate")
def evacuate():
    return jsonify(svc.evacuation())


@app.route("/api/inundation.png")
def inundation():
    # GET with query params so Leaflet can use it directly as an image URL
    params = {
        "total_mm": request.args.get("total_mm", 100),
        "duration_min": request.args.get("duration_min", 60),
        "centre": request.args.get("centre") or None,
        "soil_moisture": request.args.get("soil_moisture", 0.5),
    }
    return Response(svc.inundation_png(params), mimetype="image/png")


# ---- map tiles: a local caching proxy -----------------------------------
# Serves tiles from disk; on a miss it fetches from the upstream once and
# caches, so after one online pass (or scripts/fetch_tiles.py) the map is
# fully offline. Satellite is Sentinel-2 cloudless by EOX (CC-BY 4.0), which
# permits this kind of caching with attribution; terrain is OpenTopoMap.
TILES_DIR = os.path.join(ROOT, "data", "tiles")
TILE_UPSTREAM = {
    "sat": ("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857"
            "/default/g/{z}/{y}/{x}.jpg", "jpg", "image/jpeg"),
    "topo": ("https://a.tile.opentopomap.org/{z}/{x}/{y}.png", "png", "image/png"),
}


@app.route("/tiles/<layer>/<int:z>/<int:x>/<int:y>")
def tile(layer, z, x, y):
    if layer not in TILE_UPSTREAM:
        return Response("unknown layer", status=404)
    url_t, ext, mime = TILE_UPSTREAM[layer]
    path = os.path.join(TILES_DIR, layer, str(z), str(x), f"{y}.{ext}")
    if not os.path.exists(path):
        import urllib.request
        try:
            req = urllib.request.Request(
                url_t.format(z=z, x=x, y=y),
                headers={"User-Agent": "Tarang/1.0 (SIH26192 prototype)"})
            with urllib.request.urlopen(req, timeout=12) as r:
                data = r.read()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        except Exception:
            return Response("tile unavailable", status=404)
    return send_from_directory(os.path.dirname(path), os.path.basename(path),
                               mimetype=mime, max_age=86400)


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
