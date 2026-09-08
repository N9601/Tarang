"""
Evacuation feasibility: where to go, and whether there is time to get there.

A lead time only saves lives if people can act on it. For each settlement this
computes, from the same DEM the forecast runs on:

  1. the nearest SAFE ZONE - ground high enough above the valley floor to be
     clear of the flood, on a slope gentle enough to stand on;
  2. the walking ROUTE to it, and how long it takes, using Tobler's hiking
     function (walking speed as a function of slope - a published, citable
     relation, in keeping with the no-black-box rule);
  3. so the console can render the verdict: evacuation time against lead time.

The route depends only on terrain, so it is computed once per settlement and
cached. The feasibility verdict depends on the scenario's lead time and is made
at display time.
"""
import heapq
import math

import numpy as np

# What counts as safe: this much higher than the settlement's valley floor,
# on a slope no steeper than this. 25 m of climb clears even the 2013 stage
# with margin; 30 degrees keeps people off landslide-prone faces.
SAFE_CLIMB_M = 25.0
SAFE_SLOPE_DEG = 30.0
MAX_RADIUS_M = 4000.0            # give up beyond this (nothing safe in reach)

_D8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
_DIST = [1.0, 2 ** .5, 1.0, 2 ** .5, 1.0, 2 ** .5, 1.0, 2 ** .5]


def _tobler_ms(dh, dx):
    """Walking speed in m/s on a grade of dh/dx (Tobler's hiking function)."""
    s = dh / max(dx, 1e-6)
    kmh = 6.0 * math.exp(-3.5 * abs(s + 0.05))
    return max(kmh / 3.6, 0.05)


def route_to_safety(dom, node, climb_m=SAFE_CLIMB_M, max_radius_m=MAX_RADIUS_M):
    """Dijkstra from `node` to the nearest safe cell; returns route + minutes.

    Edge cost is traversal TIME under Tobler's function, so the result is the
    fastest walk to safety, not the shortest line - on mountain terrain those
    differ a great deal.
    """
    dem, slope, mpp = dom.dem, dom.slope, dom.mpp
    h, w = dem.shape
    r0, c0 = int(node[0]), int(node[1])
    z0 = float(dem[r0, c0])
    target_z = z0 + climb_m
    max_cells = int(max_radius_m / mpp) + 2

    dist = {}
    prev = {}
    pq = [(0.0, (r0, c0))]
    dist[(r0, c0)] = 0.0

    goal = None
    while pq:
        t, (r, c) = heapq.heappop(pq)
        if t > dist.get((r, c), 1e18):
            continue
        if dem[r, c] >= target_z and slope[r, c] <= SAFE_SLOPE_DEG:
            goal = (r, c)
            break
        if abs(r - r0) > max_cells or abs(c - c0) > max_cells:
            continue
        for k, (dr, dc) in enumerate(_D8):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < h and 0 <= nc < w):
                continue
            if slope[nr, nc] > 45:            # cliffs are not a walking route
                continue
            dx = _DIST[k] * mpp
            dh = float(dem[nr, nc] - dem[r, c])
            nt = t + dx / _tobler_ms(dh, dx)
            if nt < dist.get((nr, nc), 1e18):
                dist[(nr, nc)] = nt
                prev[(nr, nc)] = (r, c)
                heapq.heappush(pq, (nt, (nr, nc)))

    if goal is None:
        return None

    # reconstruct, thin to every few cells for a light payload
    path = []
    cur = goal
    while cur != (r0, c0):
        path.append(cur)
        cur = prev[cur]
    path.append((r0, c0))
    path.reverse()
    step = max(len(path) // 60, 1)
    pts = path[::step] + ([path[-1]] if path[-1] != path[::step][-1] else [])

    eta_min = dist[goal] / 60.0
    return {
        "route": [list(map(lambda v: round(v, 5), dom.latlon(r, c))) for r, c in pts],
        "safe": list(map(lambda v: round(v, 5), dom.latlon(*goal))),
        "eta_min": round(eta_min, 1),
        "climb_m": round(float(dem[goal] - z0), 1),
        "distance_m": round(len(path) * dom.mpp * 1.2, 0),
    }


def routes_for(dom, settlements):
    """Compute (or fail gracefully for) every settlement. Terrain-only, cacheable."""
    out = {}
    for s in settlements:
        try:
            r = route_to_safety(dom, s.node)
        except Exception:
            r = None
        if r is not None:
            r["settlement"] = s.name
            out[s.name] = r
    return out
