"""
Tarang Field Station Simulator - a SEPARATE application.

This stands in for the in-field IoT tier the problem statement describes: rain
gauges, river-stage sensors and soil-moisture probes deployed across a Himalayan
valley. It generates a realistic storm event and streams the readings, batch by
batch in accelerated time, to the Tarang backend over HTTP. Tarang ingests each
batch, re-runs the flood model, and escalates alerts on its Live Monitoring
console - so the two programs together demonstrate a real-time early-warning
pipeline, not a one-shot scenario.

Run the Tarang server first (python3 run.py), then in another terminal:

    python3 sim/field_sim.py                 # stream a cloudburst on Kedarnath
    python3 sim/field_sim.py --centre Gaurikund --speed 0.4

It is a real separate process talking to the API; nothing about it shares memory
with the server.
"""
import argparse
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import engine as core   # noqa: E402  (only to load settlement geography)
import live as livemod  # noqa: E402  (shared event generator)

DEFAULT_URL = "http://127.0.0.1:8081"


def post(url, path, body):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url + path, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b"{}")


def main():
    ap = argparse.ArgumentParser(description="Tarang field-station simulator")
    ap.add_argument("--url", default=DEFAULT_URL, help="Tarang API base URL")
    ap.add_argument("--centre", default="Kedarnath", help="storm centre settlement")
    ap.add_argument("--speed", type=float, default=0.7, help="seconds per 15-min step")
    ap.add_argument("--peak", type=float, default=110.0, help="peak rain mm/hr")
    args = ap.parse_args()

    print(f"Field simulator -> {args.url}")
    print("Loading valley geography (settlement coordinates)...")
    eng = core.Engine.load(os.path.join(ROOT, "data", "engine_mandakini.pkl"))

    post(args.url, "/api/sim/reset", {})
    print(f"Streaming a cloudburst centred on {args.centre}. Watch the Live tab.\n")

    for batch in livemod.generate_event(eng.settlements, centre=args.centre,
                                        peak_mm_hr=args.peak):
        post(args.url, "/api/ingest", batch)
        hh, mm = divmod(batch["clock_min"], 60)
        print(f"  T+{hh:02d}:{mm:02d}  rain {batch['intensity_mm_hr']:5.1f} mm/hr  "
              f"soil {batch['soil_moisture']:.0%}  "
              f"({len(batch['stations'])} stations reporting)")
        time.sleep(args.speed)

    post(args.url, "/api/sim/finish", {})       # record the event to the audit trail
    print("\nEvent complete. Alerts logged to history; forecast on the Live console.")


if __name__ == "__main__":
    main()
