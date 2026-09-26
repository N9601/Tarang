"""
Persistence: an audit trail of events and the alerts they produced.

A real early-warning system has to be accountable - what did it warn, for whom,
and when. This records every monitored event and each alert it issued, so an
official can review the history and an audit can reconstruct exactly what the
system did.

Storage is pluggable. It uses SQLite by default (a single file, in the standard
library, nothing to install), which is what runs in development and in a small
district deployment. Setting TARANG_DB to a MySQL DSN switches it to MySQL for a
larger deployment - the schema and queries are plain SQL that both accept. The
MySQL path needs `pip install pymysql`.

    export TARANG_DB="mysql://user:pass@host/tarang"   # optional; else SQLite
"""
import os
import sqlite3
import threading
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(HERE, "..", "data", "tarang.db")
DSN = os.environ.get("TARANG_DB", "")            # empty -> SQLite

_lock = threading.Lock()
_backend = None


# --------------------------------------------------------------------------
def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect():
    """Open a connection to the configured backend.

    Returns (conn, placeholder) where placeholder is '?' for SQLite or '%s' for
    MySQL, so the same query text works against both.
    """
    global _backend
    if DSN.startswith("mysql://"):
        import pymysql                            # lazy: only if MySQL is used
        from urllib.parse import urlparse
        u = urlparse(DSN)
        conn = pymysql.connect(
            host=u.hostname, port=u.port or 3306, user=u.username,
            password=u.password or "", database=(u.path or "/tarang").lstrip("/"),
            autocommit=True, cursorclass=pymysql.cursors.DictCursor)
        _backend = "mysql"
        return conn, "%s"
    conn = sqlite3.connect(SQLITE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _backend = "sqlite"
    return conn, "?"


_AUTO = {"sqlite": "INTEGER PRIMARY KEY AUTOINCREMENT",
         "mysql": "INTEGER PRIMARY KEY AUTO_INCREMENT"}


def init_db():
    with _lock:
        conn, _ = _connect()
        auto = _AUTO[_backend]
        cur = conn.cursor()
        cur.execute(f"""CREATE TABLE IF NOT EXISTS events (
            id {auto},
            created_at VARCHAR(40),
            source VARCHAR(24),
            centre VARCHAR(40),
            worst_band VARCHAR(10),
            accum_mm REAL,
            alert_count INTEGER,
            clock_min INTEGER
        )""")
        cur.execute(f"""CREATE TABLE IF NOT EXISTS alerts (
            id {auto},
            event_id INTEGER,
            created_at VARCHAR(40),
            clock_min INTEGER,
            settlement VARCHAR(40),
            band VARCHAR(10),
            peak_discharge_m3s REAL,
            lead_time_min REAL,
            text VARCHAR(400)
        )""")
        conn.commit()
        conn.close()


def record_event(snapshot, source="simulation"):
    """Persist a completed event and its alerts. Returns the new event id."""
    with _lock:
        conn, ph = _connect()
        cur = conn.cursor()
        cur.execute(
            f"INSERT INTO events (created_at, source, centre, worst_band, "
            f"accum_mm, alert_count, clock_min) VALUES ({ph},{ph},{ph},{ph},{ph},{ph},{ph})",
            (_now(), source, snapshot.get("centre"), snapshot.get("worst"),
             snapshot.get("accum_mm"), len(snapshot.get("alerts", [])),
             snapshot.get("clock_min")))
        eid = cur.lastrowid
        for a in snapshot.get("alerts", []):
            cur.execute(
                f"INSERT INTO alerts (event_id, created_at, clock_min, settlement, "
                f"band, peak_discharge_m3s, lead_time_min, text) "
                f"VALUES ({ph},{ph},{ph},{ph},{ph},{ph},{ph},{ph})",
                (eid, _now(), a.get("clock_min"), a.get("settlement"), a.get("band"),
                 a.get("peak_discharge_m3s"), a.get("lead_time_min"), a.get("text")))
        conn.commit()
        conn.close()
        return eid


def list_events(limit=50):
    with _lock:
        conn, ph = _connect()
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM events ORDER BY id DESC LIMIT {int(limit)}")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows


def get_event(event_id):
    with _lock:
        conn, ph = _connect()
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM events WHERE id={ph}", (event_id,))
        ev = cur.fetchone()
        ev = dict(ev) if ev else None
        cur.execute(f"SELECT * FROM alerts WHERE event_id={ph} ORDER BY clock_min", (event_id,))
        alerts = [dict(r) for r in cur.fetchall()]
        conn.close()
        return {"event": ev, "alerts": alerts}


def backend_name():
    return _backend or ("mysql" if DSN.startswith("mysql://") else "sqlite")


# --------------------------------------------------------------------------
# Generic helpers for the other modules (users, national alerts). Queries are
# written with '?' placeholders and rewritten for MySQL.
# --------------------------------------------------------------------------
def now():
    return _now()


def auto_increment():
    if _backend is None:
        _connect()[0].close()
    return _AUTO[_backend]


def run(sql, params=(), fetch=None):
    """Execute one statement. fetch: None (returns lastrowid), 'one', 'all'."""
    with _lock:
        conn, ph = _connect()
        # close even when the statement fails: the ALTER TABLE probes in the
        # init_db functions fail by design once the schema is up to date
        try:
            if ph != "?":
                sql = sql.replace("?", ph)
            cur = conn.cursor()
            cur.execute(sql, tuple(params))
            if fetch == "one":
                r = cur.fetchone()
                out = dict(r) if r else None
            elif fetch == "all":
                out = [dict(r) for r in cur.fetchall()]
            else:
                out = cur.lastrowid
            conn.commit()
            return out
        finally:
            conn.close()


def init_national():
    auto = auto_increment()
    run(f"""CREATE TABLE IF NOT EXISTS national_alerts (
        id {auto},
        created_at VARCHAR(40),
        site_id VARCHAR(40),
        name VARCHAR(80),
        state VARCHAR(60),
        district VARCHAR(60),
        band VARCHAR(10),
        hazard VARCHAR(40),
        score REAL,
        time_to_act_h REAL,
        pop INTEGER,
        lat REAL,
        lon REAL,
        text VARCHAR(500),
        drill INTEGER,
        ack INTEGER DEFAULT 0,
        ack_by VARCHAR(80)
    )""")


def add_national_alert(a):
    return run(
        "INSERT INTO national_alerts (created_at, site_id, name, state, district, "
        "band, hazard, score, time_to_act_h, pop, lat, lon, text, drill, ack) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)",
        (_now(), a["site_id"], a["name"], a["state"], a["district"], a["band"],
         a["hazard"], a["score"], a.get("time_to_act_h"), a.get("pop", 0),
         a.get("lat"), a.get("lon"), a["text"], 1 if a.get("drill") else 0))


def list_national_alerts(after_id=0, limit=100):
    return run("SELECT * FROM national_alerts WHERE id>? ORDER BY id DESC LIMIT " + str(int(limit)),
               (int(after_id),), fetch="all")


def ack_national_alert(alert_id, who):
    run("UPDATE national_alerts SET ack=1, ack_by=? WHERE id=?", (who, int(alert_id)))
    return True
