"""
Flash flood hydrology and slope stability.

Standard engineering methods, applied per catchment on the real DEM:

  SCS curve number      rainfall to direct runoff, with antecedent moisture
  Kirpich               time of concentration from flow length and slope
  triangular unit
  hydrograph            routes an excess-rainfall hyetograph to a discharge
                        hydrograph at the outlet
  infinite slope        factor of safety for shallow landsliding, driven by the
                        same soil moisture that drives the runoff

Everything is deterministic and inspectable: no fitted black boxes.
"""
import numpy as np


# ----------------------------------------------------------------- runoff
def curve_number(slope_deg_arr, elevation, forest_frac=0.6):
    """Spatially varying curve number.

    Steeper and higher ground sheds water faster: thin soils, more rock, less
    canopy. CN rises with slope and with elevation above the treeline.
    """
    cn = np.full(slope_deg_arr.shape, 70.0)
    cn += np.clip(slope_deg_arr - 15.0, 0, 45) * 0.45       # steeper drains faster
    treeless = np.clip((elevation - 3200.0) / 900.0, 0, 1)  # above the treeline
    cn += treeless * 12.0
    cn -= forest_frac * 4.0
    return np.clip(cn, 55.0, 98.0)


def amc_adjust(cn, soil_moisture):
    """Shift CN for antecedent moisture (AMC I dry, II normal, III wet).

    soil_moisture is 0 (dry) to 1 (saturated); this is where the IoT soil probes
    enter the model.
    """
    cn3 = 23.0 * cn / (10.0 + 0.13 * cn)
    cn1 = 4.2 * cn / (10.0 - 0.058 * cn)
    m = np.clip(soil_moisture, 0.0, 1.0)
    out = np.where(m < 0.5, cn1 + (cn - cn1) * (m / 0.5),
                   cn + (cn3 - cn) * ((m - 0.5) / 0.5))
    return np.clip(out, 30.0, 99.0)


def scs_runoff_mm(rain_mm, cn):
    """SCS-CN direct runoff depth."""
    S = 25400.0 / cn - 254.0
    Ia = 0.2 * S
    excess = np.where(rain_mm > Ia, (rain_mm - Ia) ** 2 / (rain_mm - Ia + S), 0.0)
    return excess


# ------------------------------------------------------- time of concentration
def kirpich_minutes(length_m, drop_m):
    """Kirpich time of concentration in minutes: tc = 0.0195 L^0.77 S^-0.385."""
    L = max(float(length_m), 50.0)
    H = max(float(drop_m), 1.0)
    S = H / L
    return 0.0195 * (L ** 0.77) * (S ** -0.385)


# ------------------------------------------------------------- unit hydrograph
def triangular_uh(area_km2, tc_min, dt_min=5.0):
    """SCS triangular unit hydrograph for 1 mm of excess rainfall.

    Peak at 3/8 of the base; base = 2.67 * time to peak.
    Returns discharge ordinates in cubic metres per second per mm.
    """
    tlag = 0.6 * tc_min
    tp = dt_min / 2.0 + tlag                 # time to peak, minutes
    tb = 2.67 * tp                           # base time, minutes
    qp = 0.208 * area_km2 * 1.0 / (tp / 60.0)  # m3/s per mm (area in km2, tp in h)
    n = int(np.ceil(tb / dt_min)) + 1
    t = np.arange(n) * dt_min
    q = np.where(t <= tp, qp * t / tp, qp * np.clip((tb - t) / (tb - tp), 0, None))
    return np.clip(q, 0, None)


def route(excess_mm_series, uh):
    """Convolve an excess-rainfall series with the unit hydrograph."""
    return np.convolve(np.asarray(excess_mm_series, float), uh)


# ------------------------------------------------------------ slope stability
def factor_of_safety(slope_deg_arr, soil_moisture, soil_depth_m=1.2,
                     cohesion_kpa=5.0, phi_deg=32.0,
                     gamma_soil=18.0, gamma_water=9.81):
    """Infinite slope model for shallow translational failure.

        FS = [c' + (gamma - m*gamma_w) * z * cos^2(b) * tan(phi')]
             / [gamma * z * sin(b) * cos(b)]

    FS below 1 means the slope is unstable. Saturation (m -> 1) removes
    effective stress and drops FS, which is why landslides follow the storm.
    """
    b = np.radians(np.clip(slope_deg_arr, 0.5, 80.0))
    m = np.clip(soil_moisture, 0.0, 1.0)
    z = soil_depth_m
    num = cohesion_kpa + (gamma_soil - m * gamma_water) * z * np.cos(b) ** 2 * np.tan(np.radians(phi_deg))
    den = gamma_soil * z * np.sin(b) * np.cos(b)
    return num / np.maximum(den, 1e-6)


# ------------------------------------------------------------------- storms
def design_storm(total_mm, duration_min, dt_min=5.0, peak_frac=0.4):
    """Front-loaded convective burst, the shape that drives flash floods."""
    n = max(int(duration_min / dt_min), 1)
    t = np.linspace(0, 1, n)
    shape = np.exp(-((t - peak_frac) ** 2) / (2 * 0.16 ** 2))
    shape /= shape.sum()
    return shape * total_mm


def cloudburst(total_mm=100.0, duration_min=60.0, dt_min=5.0):
    """India Meteorological Department defines a cloudburst as >100 mm in an hour."""
    return design_storm(total_mm, duration_min, dt_min, peak_frac=0.35)


# --------------------------------------------------- spatially explicit storms
def storm_field(dom, centre_rowcol, radius_km, total_mm, duration_min,
                dt_min=5.0, peak_frac=0.35):
    """A localised convective cell, not a uniform blanket.

    Real cloudbursts cover a few tens of square kilometres, so applying one
    uniformly over a 3000 square kilometre basin would badly overstate the
    flood. Depth falls off with a Gaussian from the storm centre.
    """
    h, w = dom.dem.shape
    rr, cc = np.mgrid[0:h, 0:w]
    d_km = np.hypot(rr - centre_rowcol[0], cc - centre_rowcol[1]) * dom.mpp / 1000.0
    field = np.exp(-(d_km ** 2) / (2 * (radius_km / 2.0) ** 2))
    shape = design_storm(total_mm, duration_min, dt_min, peak_frac)
    return field, shape


# ------------------------------------------------- land cover (ISRO Bhuvan)
# Standard SCS curve numbers by land-cover class (hydrologic soil group C,
# typical of thin Himalayan mountain soils). Used to anchor the CN field when
# real land-cover fractions are available from ISRO Bhuvan LULC; the
# slope/elevation heuristic above provides the spatial pattern either way.
LULC_CN = {
    "forest": 70.0, "agriculture": 81.0, "plantation": 75.0,
    "scrub": 79.0, "grassland": 79.0, "barren": 88.0, "wasteland": 85.0,
    "builtup": 90.0, "snow": 94.0, "water": 98.0,
}


def lulc_mean_cn(fractions):
    """Area-weighted curve number from land-cover fractions {class: 0..1}."""
    tot = 0.0
    acc = 0.0
    for k, f in fractions.items():
        cn = LULC_CN.get(k.lower())
        if cn is None or f <= 0:
            continue
        acc += cn * f
        tot += f
    return (acc / tot) if tot > 0 else None
