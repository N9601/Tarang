"""
Precompute the deployable artifacts.

Builds the domain and routing network once (the ~14 s of heavy work) and writes:
  data/engine_mandakini.pkl   the pickled engine the API loads at cold start
  web/public/terrain.png      the hillshade map background the frontend shows

Run this whenever the DEM, settlements, or terrain code change, then redeploy.
"""
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import engine as core      # noqa: E402
import terrain as terr     # noqa: E402

PICKLE = os.path.join(ROOT, "data", "engine_mandakini.pkl")
PNG_DIRS = [os.path.join(ROOT, "web", "public"),
            os.path.join(ROOT, "app", "static")]


def render_terrain(dom, max_px=760):
    from PIL import Image
    hs = terr.hillshade(dom.dem, dom.mpp)
    dem = dom.dem
    lo, hi = np.percentile(dem, 2), np.percentile(dem, 98)
    t = np.clip((dem - lo) / max(hi - lo, 1e-6), 0, 1)
    rgb = np.dstack([90 + t * 150, 110 + t * 120, 90 + t * 150])
    rgb *= (0.35 + 0.65 * hs)[..., None]
    img = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"), "RGB")
    h, w = dem.shape
    scale = min(max_px / w, max_px / h)
    img = img.resize((int(w * scale), int(h * scale)), Image.BILINEAR)
    for d in PNG_DIRS:
        os.makedirs(d, exist_ok=True)
        img.save(os.path.join(d, "terrain.png"))
    return img.size


def main():
    print("Building the engine (this is the slow part, once)...")
    eng = core.Engine("mandakini")

    # Drop arrays only needed while building (sink-filled DEM and the flow
    # accumulation used to snap settlements onto streams). Runtime forecasting
    # and GLOF routing use dem, slope, cn_base and fdir, not these. Nulling them
    # cuts the pickle by ~26 MB and speeds the cold-start load.
    eng.dom.filled = None
    eng.dom.acc = None

    with open(PICKLE, "wb") as f:
        pickle.dump(eng.to_blob(), f, protocol=4)
    print(f"  wrote {os.path.relpath(PICKLE)} "
          f"({os.path.getsize(PICKLE) // (1024 * 1024)} MB)")

    size = render_terrain(eng.dom)
    print(f"  wrote terrain.png {size} to web/public and app/static")

    # sanity: reload and run
    eng2 = core.Engine.load(PICKLE)
    r = eng2.run(core.Scenario(total_mm=150, centre="Kedarnath"))
    print(f"  reload check: worst={r['worst']}, "
          f"{len(r['settlements'])} settlements. Done.")


if __name__ == "__main__":
    main()
