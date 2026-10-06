"""
Vercel Python serverless entry point.

A vercel.json rewrite sends every /api/* request here, but only the valley-model
routes are implemented (settlements, run, glof, hindcast, cap); everything else
answers 404. Accounts, the national watch, alerts and dispatch need the Flask
server in app/server.py (see DEPLOY.md). The handler itself is a stdlib
BaseHTTPRequestHandler, no web framework.

The logic lives in tarang/service.py, which both this function and the local
server call, so the shared routes never diverge. The engine loads from the
precomputed pickle on the first request of a cold start (~0.6 s) and stays warm
after.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tarang"))
import service as svc   # noqa: E402


def _route(path):
    return path.rstrip("/").rsplit("/", 1)[-1]      # last segment


class handler(BaseHTTPRequestHandler):
    def _send(self, code, payload, ctype="application/json"):
        data = payload.encode("utf-8") if isinstance(payload, str) \
            else json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        route = _route(urlparse(self.path).path)
        try:
            if route == "settlements":
                return self._send(200, svc.settlements())
            if route in ("health", "api", "index"):
                return self._send(200, {"ok": True, "service": "tarang"})
            return self._send(404, {"error": f"unknown route: {route}"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    def do_POST(self):
        route = _route(urlparse(self.path).path)
        body = self._body()
        try:
            if route == "run":
                return self._send(200, svc.run(body))
            if route == "glof":
                return self._send(200, svc.glof(body))
            if route == "hindcast":
                return self._send(200, svc.hindcast(body))
            if route == "cap":
                xml = svc.cap(body)
                if xml is None:
                    return self._send(404, {"error": "unknown settlement"})
                return self._send(200, xml, ctype="application/xml")
            return self._send(404, {"error": f"unknown route: {route}"})
        except Exception as e:
            return self._send(500, {"error": str(e)})
