#!/usr/bin/env python3
"""
Tarang - one-command launcher.

    python3 run.py

Starts the app and opens it in a browser. Needs only Python and numpy; the
React frontend ships prebuilt in web/dist, so no npm is required.

Storage is auto-detected: if a local MySQL is reachable (starting the service
if possible), the audit trail uses it; otherwise it falls back to SQLite. Set
TARANG_DB yourself to override either way.
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

PICKLE = os.path.join(ROOT, "data", "engine_mandakini.pkl")
DIST = os.path.join(ROOT, "web", "dist", "index.html")
URL = "http://127.0.0.1:8081"
MYSQL_DSN = "mysql://tarang:tarang_local@127.0.0.1/tarang"


def load_secrets():
    """Read key=value lines from secrets.env (gitignored) into the environment.

    Keeps SMTP and gateway credentials out of the repository and off the
    command line. Anything already set in the environment wins.
    """
    path = os.path.join(ROOT, "secrets.env")
    if not os.path.exists(path):
        return
    n = 0
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v
            n += 1
    if n:
        print(f"  secrets.env: loaded {n} setting(s)")


def ensure_pickle():
    if os.path.exists(PICKLE):
        return
    print("First run: building the engine (about 15 seconds, once)...")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "precompute.py")],
                   check=True)


def pick_database():
    """Auto-detect storage: honour TARANG_DB, else try local MySQL, else SQLite."""
    if os.environ.get("TARANG_DB"):
        print(f"  storage: from TARANG_DB (yours)")
        return
    # try to start the service quietly (works when running as root in WSL)
    try:
        subprocess.run(["service", "mysql", "start"], capture_output=True, timeout=25)
    except Exception:
        pass
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        s.connect(("127.0.0.1", 3306))
        reachable = True
    except Exception:
        reachable = False
    finally:
        s.close()
    if reachable:
        try:
            import pymysql
            c = pymysql.connect(host="127.0.0.1", user="tarang",
                                password="tarang_local", database="tarang",
                                connect_timeout=3)
            c.close()
            os.environ["TARANG_DB"] = MYSQL_DSN
            print("  storage: MySQL (local, auto-detected)")
            return
        except Exception:
            pass
    print("  storage: SQLite (MySQL not reachable; this is fine)")


def main():
    load_secrets()
    ensure_pickle()
    pick_database()
    if not os.path.exists(DIST):
        print("Note: web/dist not found. The API will run, but build the frontend")
        print("      with `cd web && npm install && npm run build` for the full UI.")

    threading.Thread(target=lambda: (time.sleep(2.0), webbrowser.open(URL)),
                     daemon=True).start()

    print(f"\n  Tarang is starting at {URL}")
    print("  Press Ctrl+C to stop.\n")

    sys.path.insert(0, os.path.join(ROOT, "app"))
    import server                     # noqa: F401
    server.app.run(host="127.0.0.1", port=8081, debug=False)


if __name__ == "__main__":
    main()
