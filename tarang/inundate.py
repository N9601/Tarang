"""
Inundation extent: which ground actually goes under water at the peak.

Point alerts say "Kedarnath, RED". This shades the area the flood occupies, so
the map shows the water, not just a dot.

Method (simplified hydraulics, stated openly):
  1. peak discharge Q at each at-risk settlement comes from the forecast;
  2. flow depth d at the channel from Manning's equation for a wide channel,
     d = (Q n / (W sqrt(S)))^(3/5), with n = 0.05, local channel slope S walked
     from the flow-direction grid, and width W from a regime relation
     W = 10 A^0.4 (A in km2, clipped 20-120 m);
  3. water surface = channel elevation + d, and a bounded flood-fill marks every
     connected cell whose ground sits below that surface.

This is a first-order estimate - real inundation mapping uses 2-D hydraulics -
but it is honest, fast, and driven by the same physics chain as the alerts.
"""
import io
from collections import deque

import numpy as np

MANNING_N = 0.05
FILL_CAP = 90000                  # per settlement, keeps the fill bounded

_D8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]


def _channel_slope(dom, node, steps=25):
    """Local channel slope: walk `steps` cells downstream along fdir."""
    h, w = dom.dem.shape
    r, c = int(node[0]), int(node[1])
    z0 = float(dom.dem[r, c])
    dist = 0.0
    for _ in range(steps):
        k = int(dom.fdir[r, c])
        if k < 0:
            break
        dr, dc = _D8[k]
        nr, nc = r + dr, c + dc
        if not (0 <= nr < h and 0 <= nc < w):
            break
        dist += (2 ** .5 if dr and dc else 1.0) * dom.mpp
        r, c = nr, nc
    drop = max(z0 - float(dom.dem[r, c]), 0.5)
    return max(drop / max(dist, 1.0), 5e-4)


def depth_at(dom, s, peak_q):
    """Manning wide-channel depth for peak discharge at settlement s."""
    if peak_q <= 0:
        return 0.0
    W = float(np.clip(10.0 * (s.area_km2 ** 0.4), 20.0, 120.0))
    S = _channel_slope(dom, s.node)
    d = (peak_q * MANNING_N / (W * S ** 0.5)) ** 0.6
    return float(min(d, 25.0))


def flood_mask(dom, settlements, warnings):
    """Boolean mask of inundated cells for every at-risk settlement."""
    dem = dom.dem
    h, w = dem.shape
    mask = np.zeros((h, w), bool)
    by = {s.name: s for s in settlements}

    for wng in warnings:
        if wng["alert"] == "GREEN" or wng["peak_discharge_m3s"] <= 0:
            continue
        s = by.get(wng["settlement"])
        if s is None:
            continue
        d = depth_at(dom, s, wng["peak_discharge_m3s"])
        if d <= 0.2:
            continue
        r0, c0 = s.node
        wse = float(dem[r0, c0]) + d
        # bounded BFS over connected ground below the water surface
        q = deque([(int(r0), int(c0))])
        seen = {(int(r0), int(c0))}
        n = 0
        while q and n < FILL_CAP:
            r, c = q.popleft()
            if dem[r, c] > wse:
                continue
            mask[r, c] = True
            n += 1
            for dr, dc in _D8:
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    if dem[nr, nc] <= wse:
                        q.append((nr, nc))
    return mask


def overlay_png(dom, settlements, warnings, scale=2):
    """Render the flood mask as a translucent blue RGBA PNG (bytes)."""
    from PIL import Image
    mask = flood_mask(dom, settlements, warnings)
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[mask] = (25, 105, 210, 150)
    # soften the edge one cell out for a less blocky look
    img = Image.fromarray(rgba, "RGBA")
    if scale > 1:
        img = img.resize((w // scale, h // scale), Image.BILINEAR)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
