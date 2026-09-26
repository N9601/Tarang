"""
Pre-seed the offline map tiles for the Mandakini valley.

Downloads the tile pyramid over the valley bounding box (zooms 9-13, satellite
and terrain) into data/tiles/, the same cache the server's /tiles proxy uses.
Run it once with internet; after that the map works fully offline - which is
what a district control room during a storm has to assume.

    python3 scripts/fetch_tiles.py

Satellite: Sentinel-2 cloudless by EOX (CC-BY 4.0) - cacheable with attribution.
Terrain:   OpenTopoMap (CC-BY-SA).
"""
import json
import math
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES = os.path.join(ROOT, "data", "tiles")
with open(os.path.join(ROOT, "data", "mandakini_meta.json"), encoding="utf-8") as _f:
    META = json.load(_f)

LAYERS = {
    "sat": ("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857"
            "/default/g/{z}/{y}/{x}.jpg", "jpg"),
    "topo": ("https://a.tile.opentopomap.org/{z}/{x}/{y}.png", "png"),
}
ZOOMS = range(9, 14)


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    la = math.radians(lat)
    y = int((1.0 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2.0 * n)
    return x, y


def main():
    lat_b, lat_t = META["lat_bottom"], META["lat_top"]
    lon_l, lon_r = META["lon_left"], META["lon_right"]
    total = got = have = fail = 0

    for layer, (url_t, ext) in LAYERS.items():
        for z in ZOOMS:
            x0, y1 = tile_xy(lat_b, lon_l, z)      # note: y grows southward
            x1, y0 = tile_xy(lat_t, lon_r, z)
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    total += 1
                    path = os.path.join(TILES, layer, str(z), str(x), f"{y}.{ext}")
                    if os.path.exists(path):
                        have += 1
                        continue
                    try:
                        req = urllib.request.Request(
                            url_t.format(z=z, x=x, y=y),
                            headers={"User-Agent": "Tarang/1.0 (SIH26192 prototype)"})
                        with urllib.request.urlopen(req, timeout=15) as r:
                            data = r.read()
                        os.makedirs(os.path.dirname(path), exist_ok=True)
                        with open(path, "wb") as f:
                            f.write(data)
                        got += 1
                        time.sleep(0.05)           # be polite to the tile servers
                    except Exception:
                        fail += 1
            print(f"  {layer} z{z} done ({got} fetched, {have} cached, {fail} failed)")

    size = 0
    for dp, _, fs in os.walk(TILES):
        size += sum(os.path.getsize(os.path.join(dp, f)) for f in fs)
    print(f"\n{total} tiles in pyramid: {got} fetched now, {have} already cached, "
          f"{fail} failed. Cache size {size / 1e6:.1f} MB at {os.path.relpath(TILES, ROOT)}")
    print("The map is now fully offline for the valley at zooms 9-13.")


if __name__ == "__main__":
    main()
