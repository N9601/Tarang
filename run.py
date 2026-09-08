#!/usr/bin/env python3
"""
Tarang - one-command launcher.

    python3 run.py

Starts the app and opens it in a browser. Needs only Python and numpy (already
present); the React frontend is prebuilt and committed in web/dist, so no npm is
required to run the demo. If the engine pickle is missing it is built once.
"""
import os
import sys
import threading
import time
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

PICKLE = os.path.join(ROOT, "data", "engine_mandakini.pkl")
DIST = os.path.join(ROOT, "web", "dist", "index.html")
URL = "http://127.0.0.1:8081"


def ensure_pickle():
    if os.path.exists(PICKLE):
        return
    print("First run: building the engine (about 15 seconds, once)...")
    import subprocess
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "precompute.py")],
                   check=True)


def main():
    ensure_pickle()
    if not os.path.exists(DIST):
        print("Note: web/dist not found. The API will run, but build the frontend")
        print("      with `cd web && npm install && npm run build` for the full UI.")

    # open the browser shortly after the server starts
    threading.Thread(target=lambda: (time.sleep(2.0), webbrowser.open(URL)),
                     daemon=True).start()

    print(f"\n  Tarang is starting at {URL}")
    print("  Press Ctrl+C to stop.\n")

    sys.path.insert(0, os.path.join(ROOT, "app"))
    import server                     # noqa: F401  (defines the Flask app)
    server.app.run(host="127.0.0.1", port=8081, debug=False)


if __name__ == "__main__":
    main()
