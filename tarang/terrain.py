"""
Terrain and hydrology on a real DEM.

Implements the standard chain used in flood hydrology:

  fill_sinks        priority-flood depression filling, so water can always route
  flow_direction    D8 steepest-descent
  flow_accumulation upstream cell count, by processing cells high to low
  stream_network    accumulation threshold
  catchment         upstream contributing area of a pour point
  slope_deg         steepest slope per cell
  flow_length       longest flow path to an outlet, for time of concentration

All of it works on the raw elevation grid, no GIS package required.
"""
import heapq

import numpy as np

# D8 neighbour offsets and their distances (cell units)
D8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
D8_DIST = np.array([1.0, np.sqrt(2), 1.0, np.sqrt(2), 1.0, np.sqrt(2), 1.0, np.sqrt(2)])


def fill_sinks(dem, eps=1e-3):
    """Priority-flood with epsilon.

    Raises pits so every cell drains to the edge, and forces each filled cell to
    sit strictly above the one it drains into. Without that epsilon, filled
    depressions come out perfectly flat, D8 finds no downslope neighbour, and
    flow accumulation dies inside every flat instead of routing through it.
    """
    h, w = dem.shape
    filled = np.full_like(dem, np.inf, dtype=np.float64)
    closed = np.zeros((h, w), bool)
    pq = []

    for i in range(h):
        for j in (0, w - 1):
            heapq.heappush(pq, (float(dem[i, j]), i, j))
            closed[i, j] = True
            filled[i, j] = dem[i, j]
    for j in range(w):
        for i in (0, h - 1):
            if not closed[i, j]:
                heapq.heappush(pq, (float(dem[i, j]), i, j))
                closed[i, j] = True
                filled[i, j] = dem[i, j]

    while pq:
        z, i, j = heapq.heappop(pq)
        for di, dj in D8:
            ni, nj = i + di, j + dj
            if 0 <= ni < h and 0 <= nj < w and not closed[ni, nj]:
                zn = max(float(dem[ni, nj]), z + eps)
                filled[ni, nj] = zn
                closed[ni, nj] = True
                heapq.heappush(pq, (zn, ni, nj))
    return filled


def flow_direction(dem):
    """D8: index into D8 of the steepest downslope neighbour, -1 if none."""
    h, w = dem.shape
    best = np.full((h, w), -1, np.int8)
    best_slope = np.zeros((h, w))
    for k, (di, dj) in enumerate(D8):
        shifted = np.full((h, w), np.nan)
        si = slice(max(0, -di), h - max(0, di))
        sj = slice(max(0, -dj), w - max(0, dj))
        ti = slice(max(0, di), h - max(0, -di))
        tj = slice(max(0, dj), w - max(0, -dj))
        shifted[si, sj] = dem[ti, tj]
        drop = (dem - shifted) / D8_DIST[k]
        better = np.nan_to_num(drop, nan=-np.inf) > best_slope
        best[better] = k
        best_slope[better] = drop[better]
    return best


def flow_accumulation(fdir, dem):
    """Upstream cell count, accumulated from high to low elevation."""
    h, w = fdir.shape
    acc = np.ones((h, w), np.float64)
    order = np.argsort(dem.ravel())[::-1]
    for idx in order:
        i, j = divmod(int(idx), w)
        k = fdir[i, j]
        if k < 0:
            continue
        ni, nj = i + D8[k][0], j + D8[k][1]
        if 0 <= ni < h and 0 <= nj < w:
            acc[ni, nj] += acc[i, j]
    return acc


def stream_network(acc, min_cells=400):
    return acc >= min_cells


def catchment(fdir, outlet):
    """Cells draining into the outlet, by walking the flow graph upstream."""
    h, w = fdir.shape
    inside = np.zeros((h, w), bool)
    stack = [outlet]
    inside[outlet] = True
    while stack:
        i, j = stack.pop()
        for k, (di, dj) in enumerate(D8):
            ni, nj = i - di, j - dj          # candidate upstream neighbour
            if 0 <= ni < h and 0 <= nj < w and not inside[ni, nj]:
                if fdir[ni, nj] == k:        # it really drains into (i, j)
                    inside[ni, nj] = True
                    stack.append((ni, nj))
    return inside


def slope_deg(dem, m_per_px):
    gy, gx = np.gradient(dem, m_per_px)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def flow_length(fdir, dem, mask, m_per_px):
    """Distance along the flow path from each cell to the mask outlet."""
    h, w = fdir.shape
    length = np.zeros((h, w))
    order = np.argsort(dem.ravel())        # low to high
    for idx in order:
        i, j = divmod(int(idx), w)
        if not mask[i, j]:
            continue
        k = fdir[i, j]
        if k < 0:
            continue
        ni, nj = i + D8[k][0], j + D8[k][1]
        if 0 <= ni < h and 0 <= nj < w and mask[ni, nj]:
            length[i, j] = length[ni, nj] + D8_DIST[k] * m_per_px
    return length


def find_outlet(acc, mask=None):
    """Cell with the largest upstream area, i.e. the main valley outlet."""
    a = acc.copy()
    if mask is not None:
        a[~mask] = -1
    return np.unravel_index(np.argmax(a), a.shape)


def hillshade(dem, m_per_px, az=315.0, alt=45.0):
    gy, gx = np.gradient(dem, m_per_px)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az_r, alt_r = np.radians(az), np.radians(alt)
    hs = (np.sin(alt_r) * np.cos(slope)
          + np.cos(alt_r) * np.sin(slope) * np.cos(az_r - aspect))
    return np.clip(hs, 0, 1)
