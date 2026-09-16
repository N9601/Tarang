"""
Prepare a clean, populated state for a demonstration.

    python3 scripts/seed_demo.py            # set up
    python3 scripts/seed_demo.py --reset    # withdraw active advisories only

Adds responder contacts using ONLY genuine public numbers (the national and
per-district toll-free lines that exist in every state), so the dispatch panel
shows a realistic directory without inventing anyone's private number. Sets the
demo account's coverage area so in-app delivery has a recipient.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))
sys.path.insert(0, ROOT)

# Pick storage exactly as the launcher does (secrets.env, then TARANG_DB, then a
# reachable local MySQL, else SQLite), so the demo data lands in the database
# the app will actually open.
import run as launcher   # noqa: E402
launcher.load_secrets()
launcher.pick_database()

import store      # noqa: E402
import contacts   # noqa: E402
import dispatch   # noqa: E402
import users      # noqa: E402

DEMO_EMAIL = "demo@tarang.local"
DEMO_PW = "tarang-demo-2026"
DEMO_STATE = "Kerala"
DEMO_DISTRICT = "Wayanad"

# Genuine public lines. Nothing invented.
SEED = [
    {"org": "District Emergency Operations Centre", "role": "Duty officer, DDMA",
     "phone": "1077", "kind": "control_room",
     "notes": "National district disaster toll-free line"},
    {"org": "District police control room", "role": "Emergency response",
     "phone": "112", "kind": "police",
     "notes": "Emergency Response Support System"},
    {"org": "State Emergency Operations Centre", "role": "SDMA duty officer",
     "phone": "1070", "kind": "control_room", "district": "",
     "notes": "State disaster toll-free line"},
    {"org": "Ambulance and medical response", "role": "Chief Medical Officer cell",
     "phone": "108", "kind": "medical",
     "notes": "Emergency medical services"},
    {"org": "Fire and rescue services", "role": "Station officer",
     "phone": "101", "kind": "response", "notes": "Fire emergency"},
]


def reset():
    store.run("UPDATE advisories SET active=0")
    print("cleared active advisories")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true",
                    help="only withdraw active advisories (drills live in the running "
                         "server; clear them from the console)")
    ap.add_argument("--state", default=DEMO_STATE)
    ap.add_argument("--district", default=DEMO_DISTRICT)
    args = ap.parse_args()

    users.init_db()
    contacts.init_db()
    dispatch.init_db()                      # the advisories table reset() clears

    if args.reset:
        reset()
        return

    # 1. demo account exists and covers the demo district
    u = store.run("SELECT * FROM users WHERE email=?", (DEMO_EMAIL,), fetch="one")
    if not u:
        res, err = users.signup({
            "name": "Duty Officer", "email": DEMO_EMAIL, "password": DEMO_PW,
            "role": "District Disaster Management Officer",
            "organisation": f"DDMA {args.district} (demo)",
            "state": args.state, "district": args.district})
        if err:
            print("signup failed:", err)
            return
        uid = res["user"]["id"]
        print("created demo account", DEMO_EMAIL)
    else:
        uid = u["id"]
    users.update_profile(uid, {"state": args.state, "district": args.district,
                               "organisation": f"DDMA {args.district} (demo)"})
    print(f"demo account covers {args.district}, {args.state}")

    # 2. responder directory for that district (public numbers only)
    existing = {(c["org"], c["district"]) for c in contacts.list_all(args.state)}
    added = 0
    for c in SEED:
        district = c.get("district", args.district)
        if (c["org"], district) in existing:
            continue
        contacts.add({**c, "state": args.state, "district": district}, "demo setup")
        added += 1
    print(f"responder contacts added: {added} (total for {args.state}: "
          f"{len(contacts.list_all(args.state))})")

    # 3. clean slate for the live demo
    reset()

    n_users = store.run("SELECT COUNT(*) AS n FROM users WHERE state=?", (args.state,), fetch="one")["n"]
    print(f"\nready: {n_users} account(s) cover {args.state}; drill {args.district} to fire the chain.")
    print(f"sign in as {DEMO_EMAIL} / {DEMO_PW}  (or the Continue with demo access button)")


if __name__ == "__main__":
    main()
