"""
Fetch land-cover fractions for the valley from ISRO Bhuvan LULC.

Writes data/mandakini_lulc.json, which the Domain uses to anchor curve numbers
to real land cover (the heuristic keeps supplying the spatial pattern). Re-run
scripts/precompute.py afterwards so the pickle bakes it in.

Auth: reads BHUVAN_TOKEN from the environment (mint one on the Bhuvan API
portal, LULC theme - tokens last a day). Never store the token in the repo.

    export BHUVAN_TOKEN="..."
    python3 scripts/fetch_lulc.py --district rudraprayag        # fetch
    python3 scripts/fetch_lulc.py --probe                       # inspect raw API
    python3 scripts/fetch_lulc.py --set forest=0.55,scrub=0.18,agriculture=0.08,barren=0.12,snow=0.07
                                                                # manual entry, if
                                                                # read off the portal

The Bhuvan API's exact response shape varies by service version, so --probe
prints the raw body; adjust --url if NRSC has moved the endpoint.
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "mandakini_lulc.json")

# Candidate endpoints for the LULC statistics theme on the Bhuvan API portal.
CANDIDATES = [
    "https://bhuvan-app1.nrsc.gov.in/api/lulc/curl_lulc_new.php",
    "https://bhuvan-app1.nrsc.gov.in/api/lulc/curl_lulc.php",
]

# Map Bhuvan LULC class names onto the model's classes.
CLASS_MAP = {
    "forest": "forest", "evergreen": "forest", "deciduous": "forest",
    "scrub": "scrub", "shrub": "scrub", "grass": "grassland",
    "agricult": "agriculture", "crop": "agriculture", "fallow": "agriculture",
    "plantation": "plantation",
    "built": "builtup", "urban": "builtup",
    "barren": "barren", "rock": "barren", "rocky": "barren",
    "waste": "wasteland",
    "snow": "snow", "glacier": "snow",
    "water": "water", "river": "water",
}


def classify(name):
    n = name.lower()
    for key, cls in CLASS_MAP.items():
        if key in n:
            return cls
    return None


def write_out(fractions, source):
    total = sum(fractions.values()) or 1.0
    fractions = {k: round(v / total, 4) for k, v in fractions.items()}
    json.dump({"fractions": fractions, "source": source,
               "fetched": date.today().isoformat()},
              open(OUT, "w"), indent=2)
    import importlib
    sys.path.insert(0, os.path.join(ROOT, "tarang"))
    hyd = importlib.import_module("hydrology")
    cn = hyd.lulc_mean_cn(fractions)
    print(f"Wrote {os.path.relpath(OUT, ROOT)}")
    print(f"  fractions: {fractions}")
    print(f"  LULC-weighted curve number: {cn:.1f}" if cn else "  (no usable classes)")
    print("Now run: python3 scripts/precompute.py   (bakes it into the engine pickle)")


def main():
    ap = argparse.ArgumentParser(description="Fetch ISRO Bhuvan LULC for the valley")
    ap.add_argument("--district", default="rudraprayag")
    ap.add_argument("--state", default="uttarakhand")
    ap.add_argument("--year", default="1112", help="Bhuvan LULC cycle code")
    ap.add_argument("--url", default=None, help="override the API endpoint")
    ap.add_argument("--probe", action="store_true", help="print the raw response")
    ap.add_argument("--set", dest="manual", default=None,
                    help="manual fractions, e.g. forest=0.55,scrub=0.2,...")
    args = ap.parse_args()

    if args.manual:
        fr = {}
        for part in args.manual.split(","):
            k, v = part.split("=")
            fr[k.strip()] = float(v)
        write_out(fr, "ISRO Bhuvan LULC (entered from portal)")
        return

    token = os.environ.get("BHUVAN_TOKEN", "").strip()
    if not token:
        sys.exit("Set BHUVAN_TOKEN in the environment (Bhuvan API portal, LULC "
                 "theme), or use --set to enter fractions read off the portal.")

    urls = [args.url] if args.url else CANDIDATES
    params = {"district": args.district, "state": args.state,
              "year": args.year, "token": token}
    for base in urls:
        url = base + "?" + urllib.parse.urlencode(params)
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Tarang/1.0 (SIH26192 prototype)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8", "replace")
        except Exception as e:
            print(f"  {base} -> {type(e).__name__}: {e}")
            continue

        if args.probe:
            print(f"--- {base} ---")
            print(body[:3000])
            continue

        # Try to parse: Bhuvan usually returns JSON rows with class + area.
        try:
            data = json.loads(body)
        except Exception:
            print(f"  {base}: non-JSON response ({len(body)} bytes); "
                  f"run with --probe to inspect, or use --set.")
            continue
        rows = data if isinstance(data, list) else \
            data.get("data") or data.get("results") or []
        fr = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = str(row.get("class") or row.get("lulc_class") or
                       row.get("description") or "")
            area = row.get("area") or row.get("area_ha") or row.get("percent")
            cls = classify(name)
            if cls and area:
                try:
                    fr[cls] = fr.get(cls, 0.0) + float(area)
                except ValueError:
                    pass
        if fr:
            write_out(fr, "ISRO Bhuvan LULC (API)")
            return
        print(f"  {base}: response parsed but no LULC classes recognised; "
              f"--probe to inspect.")

    if not args.probe:
        sys.exit("No endpoint yielded usable data. Use --probe to see raw "
                 "responses, --url to point at the right endpoint, or --set to "
                 "enter the fractions shown on the Bhuvan portal.")


if __name__ == "__main__":
    main()
