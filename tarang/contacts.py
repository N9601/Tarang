"""
Responder directory: who must be told when a place is in danger.

Three layers, merged per state and district:
  * seed (data/contacts.json): national helplines and the NDRF battalion
    responsible for each state. Public numbers only; nothing invented.
  * team contacts: real DDMA, police control room, SDRF and hospital contacts
    that the response team enters in the console. Stored in the database.
  * registered users: Tarang accounts whose coverage area matches. They get
    in-app notifications and, if configured, email/SMS/Telegram.
"""
import json
import os

import store

HERE = os.path.dirname(os.path.abspath(__file__))
SEED_PATH = os.path.join(HERE, "..", "data", "contacts.json")
with open(SEED_PATH, encoding="utf-8") as _f:
    SEED = json.load(_f)

KINDS = ["authority", "control_room", "police", "response", "medical", "helpline", "community", "other"]


def init_db():
    auto = store.auto_increment()
    store.run(f"""CREATE TABLE IF NOT EXISTS contacts (
        id {auto},
        created_at VARCHAR(40),
        added_by VARCHAR(80),
        state VARCHAR(60),
        district VARCHAR(60),
        org VARCHAR(120),
        role VARCHAR(120),
        name VARCHAR(80),
        phone VARCHAR(40),
        email VARCHAR(160),
        telegram VARCHAR(40),
        kind VARCHAR(20),
        notes VARCHAR(200)
    )""")


def add(d, who):
    kind = d.get("kind") if d.get("kind") in KINDS else "other"
    return store.run(
        "INSERT INTO contacts (created_at, added_by, state, district, org, role, name, "
        "phone, email, telegram, kind, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (store.now(), who, (d.get("state") or "").strip()[:60], (d.get("district") or "").strip()[:60],
         (d.get("org") or "").strip()[:120], (d.get("role") or "").strip()[:120],
         (d.get("name") or "").strip()[:80], (d.get("phone") or "").strip()[:40],
         (d.get("email") or "").strip()[:160], (d.get("telegram") or "").strip()[:40],
         kind, (d.get("notes") or "").strip()[:200]))


def delete(cid):
    store.run("DELETE FROM contacts WHERE id=?", (int(cid),))
    return True


def list_all(state=None):
    if state:
        return store.run("SELECT * FROM contacts WHERE state=? ORDER BY district, kind", (state,), fetch="all")
    return store.run("SELECT * FROM contacts ORDER BY state, district, kind", fetch="all")


def ndrf_for(state):
    return [b["bn"] for b in SEED["ndrf"] if state in b["states"]]


def responders_for(state, district=None):
    """Everyone who should be alerted for a place, grouped by layer."""
    team = store.run(
        "SELECT * FROM contacts WHERE state=? AND (district=? OR district='' OR district IS NULL) "
        "ORDER BY district DESC, kind", (state, district or ""), fetch="all")
    users = store.run(
        "SELECT id, name, email, role, organisation, state, district, phone, telegram "
        "FROM users WHERE state=? ORDER BY district", (state,), fetch="all")
    # district-matched users first
    users.sort(key=lambda u: 0 if (district and (u.get("district") or "").lower() == district.lower()) else 1)
    return {
        "state": state, "district": district,
        "national": SEED["national"],
        "ndrf": ndrf_for(state),
        "district_roles": SEED["district_roles"],
        "team": team,
        "users": users,
    }
