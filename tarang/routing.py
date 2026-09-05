"""
Valley-scale flood routing.

Treating each settlement independently is wrong for a real warning system. A
cloudburst sitting on the headwaters produces a catchment-mean rainfall at a
downstream town that is tiny, falls below the SCS initial abstraction, and the
lumped calculation reports no flood at all, while in reality a wall of water is
already on its way down the channel.

This module fixes that by routing the valley as a network:

  1. work out which settlement drains into which, from the catchment masks
  2. give each node only its incremental area, so runoff is never double counted
  3. compute the local hydrograph on that incremental area
  4. translate each upstream hydrograph downstream by the channel travel time and
     attenuate it, then add it in

Travel time uses a kinematic wave celerity from the channel slope, and
attenuation uses a linear reservoir, which is the usual lag-and-route treatment
when full Muskingum-Cunge parameters are not available.
"""
import numpy as np

import hydrology as hyd
import terrain
import predict

D8 = terrain.D8
D8_DIST = terrain.D8_DIST


def travel_distance(fdir, start, target, m_per_px, max_steps=500000):
    """Channel distance from `start` down the flow path to `target`."""
    h, w = fdir.shape
    i, j = int(start[0]), int(start[1])
    tgt = (int(target[0]), int(target[1]))
    dist = 0.0
    for _ in range(max_steps):
        if (i, j) == tgt:
            return dist
        k = fdir[i, j]
        if k < 0:
            return None
        di, dj = D8[int(k)]
        ni, nj = i + di, j + dj
        if not (0 <= ni < h and 0 <= nj < w):
            return None
        dist += float(D8_DIST[int(k)]) * m_per_px
        i, j = ni, nj
    return None


def build_network(dom, settlements):
    """Upstream/downstream tree, incremental areas, and channel travel times."""
    n = len(settlements)
    parent = {}
    for bi in range(n):
        b = settlements[bi]
        cands = [ai for ai in range(n)
                 if ai != bi
                 and settlements[ai].area_km2 > b.area_km2
                 and settlements[ai].mask[b.node]]
        parent[bi] = min(cands, key=lambda ai: settlements[ai].area_km2) if cands else None

    children = {i: [] for i in range(n)}
    for bi, ai in parent.items():
        if ai is not None:
            children[ai].append(bi)

    incremental = {}
    for i, s in enumerate(settlements):
        m = s.mask.copy()
        for c in children[i]:
            m &= ~settlements[c].mask
        incremental[i] = m

    lag_min = {}
    for bi, ai in parent.items():
        if ai is None:
            continue
        d = travel_distance(dom.fdir, settlements[bi].node,
                            settlements[ai].node, dom.mpp)
        if d is None or d <= 0:
            lag_min[bi] = None
            continue
        z_up = float(dom.dem[settlements[bi].node])
        z_dn = float(dom.dem[settlements[ai].node])
        slope = max((z_up - z_dn) / max(d, 1.0), 1e-4)
        v = 20.0 * 1.31 * np.sqrt(slope)        # Manning, n = 0.05, R about 1.5 m
        v = float(np.clip(v, 0.8, 6.0))
        lag_min[bi] = d / v / 60.0

    return {"parent": parent, "children": children,
            "incremental": incremental, "lag_min": lag_min,
            "distance_m": {bi: travel_distance(dom.fdir, settlements[bi].node,
                                               settlements[ai].node, dom.mpp)
                           for bi, ai in parent.items() if ai is not None}}


def lag_and_route(q, lag_min, dt_min, K_min):
    """Translate a hydrograph downstream and attenuate it."""
    shift = max(int(round(lag_min / dt_min)), 0)
    qq = np.concatenate([np.zeros(shift), np.asarray(q, float)])
    C = dt_min / (K_min + dt_min)
    out = np.zeros_like(qq)
    prev = 0.0
    for i, v in enumerate(qq):
        prev = prev + C * (v - prev)
        out[i] = prev
    return out


def forecast_network(dom, settlements, net, field, shape, moisture,
                     dt_min=5.0, soil_depth_m=1.2):
    """Route the whole valley and return a warning per settlement."""
    n = len(settlements)
    local_q = {}

    for i, s in enumerate(settlements):
        m = net["incremental"][i]
        area = float(m.sum() * dom.cell_km2)
        if area <= 0 or not m.any():
            local_q[i] = np.zeros(len(shape) + 2)
            continue
        rain = np.asarray(shape, float) * float(field[m].mean())
        cn = hyd.amc_adjust(dom.cn_base[m].mean(), moisture)
        cum = hyd.scs_runoff_mm(np.cumsum(rain), cn)
        excess = np.diff(np.concatenate([[0.0], cum]))
        uh = hyd.triangular_uh(area, s.tc_min, dt_min)
        local_q[i] = hyd.route(excess, uh)

    total_q = {}
    for i in sorted(range(n), key=lambda k: settlements[k].area_km2):
        q = np.array(local_q[i], float)
        for c in net["children"][i]:
            lag = net["lag_min"].get(c)
            if lag is None or c not in total_q:
                continue
            routed = lag_and_route(total_q[c], lag, dt_min, max(lag / 3.0, dt_min))
            L = max(len(q), len(routed))
            q = np.pad(q, (0, L - len(q))) + np.pad(routed, (0, L - len(routed)))
        total_q[i] = q

    onset = int(np.argmax(np.asarray(shape) > 0.5)) if np.any(np.asarray(shape) > 0.5) else 0
    out = {}
    for i, s in enumerate(settlements):
        q = total_q[i]
        peak_idx = int(np.argmax(q)) if len(q) else 0
        peak_q = float(q[peak_idx]) if len(q) else 0.0
        band, text = predict.severity(peak_q, s.area_km2)
        fs = hyd.factor_of_safety(dom.slope[s.mask], moisture, soil_depth_m)
        steep = dom.slope[s.mask] > 25
        out[s.name] = {
            "settlement": s.name,
            "population": s.population,
            "catchment_km2": round(s.area_km2, 1),
            "incremental_km2": round(float(net["incremental"][i].sum() * dom.cell_km2), 1),
            "peak_discharge_m3s": round(peak_q, 1),
            "unit_discharge_m3s_km2": round(peak_q / max(s.area_km2, 0.1), 2),
            "time_to_peak_min": round(peak_idx * dt_min, 1),
            "lead_time_min": round(max(peak_idx * dt_min - onset * dt_min, 0.0), 1),
            "alert": band,
            "message": text,
            "landslide_unstable_slope_pct": round(
                float((fs[steep] < 1.0).mean()) * 100 if steep.any() else 0.0, 1),
            "hydrograph": [round(float(v), 2) for v in q[:int(24 * 60 / dt_min)]],
            "dt_min": dt_min,
        }
    return out
