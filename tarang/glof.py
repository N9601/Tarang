"""
Non-rainfall trigger: glacial-lake-outburst / dam-break flood.

The 2013 Kedarnath rainfall hindcast reproduces the 16 June rainfall flood, but
the blow that destroyed the town was the Chorabari moraine-dam burst at ~06:45
on 17 June - a glacial-lake-outburst flood (GLOF). No rainfall model can see it:
there is no rain to drive it. The August 2026 Trishuli disaster in Nepal made
the same point at scale - a glacier collapse, essentially zero rainfall, 700+
dead, and a joint early-warning system tuned only for monsoon floods that never
fired.

The fix is not a new model but a new INPUT. Tarang's routing is already
trigger-agnostic: it translates a hydrograph down the channel network by travel
time and attenuation, and it does not care what put the water in the channel.
So a GLOF is handled by injecting a dam-break hydrograph at the source node and
routing it downstream exactly as a rainfall hydrograph would be routed. This is
the "source term" the PRD calls for.

The lesson from both disasters is the same and it is what this module makes
visible: the settlement at the source gets almost no warning (Gyirong: 7 minutes;
Kedarnath: minutes), but every settlement downstream gets progressively more -
time that, in 2013 and 2026, nobody used because nothing was watching the source.
A seismic or lake-level trip at the source is detectable in seconds; the flood
wave takes minutes to hours to reach the towns below.
"""
import numpy as np

import routing
import predict
import engine as core

# Recorded 2013 Chorabari lake breach (docs/hindcast_2013.md)
CHORABARI_VOLUME_M3 = 0.61e6      # ~6.1 x 10^5 m3 released
CHORABARI_AVG_Q = 1429.0          # average breach discharge, m3/s


def dam_break_hydrograph(volume_m3, peak_q, dt_min=1.0, peak_frac=0.35):
    """A triangular dam-break pulse: area = released volume, height = peak flow.

    GLOF outflow rises fast and falls off; a triangle is the standard first
    approximation when the full breach curve is unknown. Base width follows from
    conservation of volume (area of the triangle), so volume and peak together
    fix the shape.
    """
    base_s = 2.0 * volume_m3 / peak_q            # seconds, so 0.5*base*peak = V
    base_min = base_s / 60.0
    n = max(int(np.ceil(base_min / dt_min)) + 1, 3)
    t = np.arange(n) * dt_min
    tp = peak_frac * base_min
    q = np.where(t <= tp, peak_q * t / max(tp, 1e-6),
                 peak_q * np.clip((base_min - t) / max(base_min - tp, 1e-6), 0, None))
    return np.clip(q, 0.0, None)


def _celerity(slope):
    """Flood-wave celerity on a channel slope, m/s. GLOF/debris surges move
    faster than a rainfall flood, so the band is higher than the routing default."""
    v = 20.0 * 1.31 * np.sqrt(max(slope, 1e-4))
    return float(np.clip(v, 1.5, 12.0))


def run_glof(source="Kedarnath", volume_m3=CHORABARI_VOLUME_M3,
             peak_q=2.0 * CHORABARI_AVG_Q, dt_min=1.0, domain="mandakini",
             eng=None):
    """Inject a dam-break pulse at `source` and route it to every downstream node.

    Returns a per-settlement list: peak discharge, arrival/lead time (travel time
    from the source, i.e. the warning available if the breach is detected at
    source), and severity band. Pass a preloaded `eng` to skip engine init.
    """
    if eng is None:
        eng = core.Engine(domain)
    dom, settlements = eng.dom, eng.settlements
    by_name = {s.name: s for s in settlements}
    if source not in by_name:
        raise ValueError(f"unknown source settlement: {source}")
    src = by_name[source]

    hydro = dam_break_hydrograph(volume_m3, peak_q, dt_min)

    out = []
    for s in settlements:
        if s.name == source:
            q, lead = hydro, 0.0                  # the source itself
        else:
            d = routing.travel_distance(dom.fdir, src.node, s.node, dom.mpp)
            if d is None or d <= 0:
                continue                          # not downstream of the source
            z_up = float(dom.dem[src.node])
            z_dn = float(dom.dem[s.node])
            slope = max((z_up - z_dn) / max(d, 1.0), 1e-4)
            v = _celerity(slope)
            lag_min = d / v / 60.0
            q = routing.lag_and_route(hydro, lag_min, dt_min, max(lag_min / 3.0, dt_min))
            lead = lag_min

        peak = float(np.max(q)) if len(q) else 0.0
        band, msg = predict.severity(peak, s.area_km2)
        out.append({
            "settlement": s.name, "population": s.population,
            "catchment_km2": round(s.area_km2, 1),
            "peak_discharge_m3s": round(peak, 1),
            "unit_discharge_m3s_km2": round(peak / max(s.area_km2, 0.1), 2),
            "lead_time_min": round(lead, 1),
            "alert": band, "message": msg,
            "distance_km": None if s.name == source else round(d / 1000.0, 1),
        })
    out.sort(key=lambda w: w["lead_time_min"])
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="GLOF / dam-break source-term trigger")
    ap.add_argument("--source", default="Kedarnath")
    ap.add_argument("--volume", type=float, default=CHORABARI_VOLUME_M3)
    ap.add_argument("--peak", type=float, default=2.0 * CHORABARI_AVG_Q)
    args = ap.parse_args()

    rows = run_glof(args.source, args.volume, args.peak)
    print(f"GLOF source term at {args.source}: "
          f"{args.volume:.2e} m3 released, peak {args.peak:.0f} m3/s")
    print("(what a rainfall model reports here: nothing - there is no rain)\n")
    print(f"  {'settlement':14s} {'alert':7s} {'peak m3/s':>10s} "
          f"{'dist km':>8s} {'lead min':>9s}")
    for w in rows:
        dist = "-" if w["distance_km"] is None else f'{w["distance_km"]:.1f}'
        print(f'  {w["settlement"]:14s} {w["alert"]:7s} '
              f'{w["peak_discharge_m3s"]:10.1f} {dist:>8s} {w["lead_time_min"]:9.0f}')
