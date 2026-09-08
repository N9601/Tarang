"""
Accounts for response-team users: sign-up, sign-in, sessions.

Passwords are stored only as salted hashes (werkzeug's PBKDF2). A session is a
random token handed to the browser and checked on protected routes. This is a
real, if small, auth layer; a government deployment would put it behind the
department single sign-on (NIC Parichay) and keep the same session shape.
"""
import re
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

import store

ROLES = [
    "District Disaster Management Officer",
    "State EOC Operator (SDMA)",
    "NDRF / SDRF Response Team",
    "Block / Field Officer",
    "Aapda Mitra Volunteer Coordinator",
]

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def init_db():
    auto = store.auto_increment()
    store.run(f"""CREATE TABLE IF NOT EXISTS users (
        id {auto},
        created_at VARCHAR(40),
        name VARCHAR(80),
        email VARCHAR(160) UNIQUE,
        password_hash VARCHAR(255),
        role VARCHAR(80),
        organisation VARCHAR(120),
        state VARCHAR(60),
        district VARCHAR(60),
        phone VARCHAR(20),
        telegram VARCHAR(40),
        coverage_set INTEGER DEFAULT 0
    )""")
    # older databases: add the columns if missing (both engines tolerate the try)
    for col, typ in (("telegram", "VARCHAR(40)"), ("coverage_set", "INTEGER DEFAULT 0")):
        try:
            store.run(f"ALTER TABLE users ADD COLUMN {col} {typ}")
        except Exception:
            pass
    store.run(f"""CREATE TABLE IF NOT EXISTS sessions (
        token VARCHAR(64) PRIMARY KEY,
        user_id INTEGER,
        created_at VARCHAR(40)
    )""")


def _public(u):
    return {k: u.get(k) for k in ("id", "name", "email", "role", "organisation",
                                  "state", "district", "phone", "telegram",
                                  "coverage_set", "created_at")}


def signup(d):
    name = (d.get("name") or "").strip()
    email = (d.get("email") or "").strip().lower()
    pw = d.get("password") or ""
    if len(name) < 2:
        return None, "Name is required."
    if not _EMAIL.match(email):
        return None, "A valid email address is required."
    if len(pw) < 8:
        return None, "Password must be at least 8 characters."
    role = d.get("role") if d.get("role") in ROLES else ROLES[0]
    if store.run("SELECT id FROM users WHERE email=?", (email,), fetch="one"):
        return None, "An account with this email already exists."
    uid = store.run(
        "INSERT INTO users (created_at, name, email, password_hash, role, "
        "organisation, state, district, phone) VALUES (?,?,?,?,?,?,?,?,?)",
        (store.now(), name, email, generate_password_hash(pw), role,
         (d.get("organisation") or "").strip()[:120],
         (d.get("state") or "").strip()[:60],
         (d.get("district") or "").strip()[:60],
         (d.get("phone") or "").strip()[:20]))
    return _issue(uid), None


def login(email, pw):
    email = (email or "").strip().lower()
    u = store.run("SELECT * FROM users WHERE email=?", (email,), fetch="one")
    if not u or not check_password_hash(u["password_hash"], pw or ""):
        return None, "Email or password is incorrect."
    return _issue(u["id"]), None


def _issue(uid):
    token = secrets.token_hex(32)
    store.run("INSERT INTO sessions (token, user_id, created_at) VALUES (?,?,?)",
              (token, uid, store.now()))
    u = store.run("SELECT * FROM users WHERE id=?", (uid,), fetch="one")
    return {"token": token, "user": _public(u)}


def me(token):
    if not token:
        return None
    s = store.run("SELECT user_id FROM sessions WHERE token=?", (token,), fetch="one")
    if not s:
        return None
    u = store.run("SELECT * FROM users WHERE id=?", (s["user_id"],), fetch="one")
    return _public(u) if u else None


def logout(token):
    if token:
        store.run("DELETE FROM sessions WHERE token=?", (token,))
    return True


def update_profile(uid, d):
    """Coverage area and contact preferences the user sets after sign-up."""
    fields = {}
    for k, n in (("state", 60), ("district", 60), ("phone", 20), ("organisation", 120),
                 ("telegram", 40)):
        if k in d:
            fields[k] = (d.get(k) or "").strip()[:n]
    if d.get("role") in ROLES:
        fields["role"] = d["role"]
    if "state" in fields:
        fields["coverage_set"] = 1
    if not fields:
        return me_by_id(uid)
    sets = ", ".join(f"{k}=?" for k in fields)
    store.run(f"UPDATE users SET {sets} WHERE id=?", tuple(fields.values()) + (uid,))
    return me_by_id(uid)


def me_by_id(uid):
    u = store.run("SELECT * FROM users WHERE id=?", (uid,), fetch="one")
    return _public(u) if u else None


def count():
    r = store.run("SELECT COUNT(*) AS n FROM users", fetch="one")
    return int(r["n"]) if r else 0
