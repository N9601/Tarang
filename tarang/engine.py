"""
Tarang core engine.

One clean entry point over the whole pipeline. Everything below it (terrain
conditioning, catchment delineation, curve-number runoff, unit hydrographs,
valley routing, slope stability) already exists as separate, inspectable
modules; this ties them into a single object the UI and the command line can
both drive.

    eng = Engine()                       # loads the DEM, builds the network once
    result = eng.run(Scenario(...))      # runs one storm, returns per-settlement alerts

The heavy terrain work happens once at construction and is cached to disk, so a
run is sub-second: that is the property that matters when new rainfall or sensor
data lands and a fresh warning is needed immediately.
"""
import os
from dataclasses import dataclass, field, asdict
from typing import Optional

import numpy as np

import predict
import routing
import hydrology as hyd


@dataclass
class Scenario:
    """One storm over the valley, plus how wet the ground already is.

    The storm is a localised convective cell, not a uniform blanket: it sits at
    `centre` (a named settlement, or a lat/lon) with a Gaussian falloff, which
    is what a real cloudburst looks like and what makes upstream/downstream lead
    time meaningful.
    """
    total_mm: float = 100.0            # rain depth at the storm centre
    duration_min: float = 60.0        # over this long (IMD cloudburst: 100 mm/hr)
    radius_km: float = 8.0            # convective cell size
    centre: Optional[str] = None      # settlement name to centre the storm on
    centre_latlon: Optional[tuple] = None
    soil_moisture: float = 0.5        # 0 dry .. 1 saturated (from soil probes)
    dt_min: float = 5.0

    def label(self):
        where = self.centre or (
            f"{self.centre_latlon}" if self.centre_latlon else "valley head")
        return (f"{self.total_mm:.0f} mm / {self.duration_min:.0f} min at {where}, "
                f"soil {self.soil_moisture:.0%}")


class Engine:
    def __init__(self, domain_name="mandakini", rebuild=False):
        self.dom = predict.Domain(domain_name, rebuild=rebuild)
        self.settlements = predict.load_settlements(self.dom)
        self.net = routing.build_network(self.dom, self.settlements)
        self._by_name = {s.name: s for s in self.settlements}

    # ---- fast construction from a precomputed blob ----------------------
    # Building the domain and routing network takes ~14 s; loading a pickle of
    # the finished objects takes under a second. That difference is what makes a
    # serverless deploy viable: the heavy work runs once at build time, and each
    # cold start just loads the result.
    def to_blob(self):
        return {"dom": self.dom, "settlements": self.settlements, "net": self.net}

    @classmethod
    def from_blob(cls, blob):
        self = cls.__new__(cls)
        self.dom = blob["dom"]
        self.settlements = blob["settlements"]
        self.net = blob["net"]
        self._by_name = {s.name: s for s in self.settlements}
        return self

    @classmethod
    def load(cls, path):
        import pickle
        with open(path, "rb") as f:
            return cls.from_blob(pickle.load(f))

    # ---- geography -------------------------------------------------------
    def settlement_summaries(self):
        return [s.summary() for s in self.settlements]

    def _storm_centre_rowcol(self, sc: Scenario):
        if sc.centre and sc.centre in self._by_name:
            return self._by_name[sc.centre].node
        if sc.centre_latlon:
            return self.dom.rowcol(*sc.centre_latlon)
        # default: the highest settlement, i.e. the headwaters
        top = max(self.settlements, key=lambda s: s.elev)
        return top.node

    # ---- the run ---------------------------------------------------------
    def run(self, sc: Scenario):
        """Route one storm through the whole valley and return the warnings."""
        centre = self._storm_centre_rowcol(sc)
        field, shape = hyd.storm_field(
            self.dom, centre, sc.radius_km, sc.total_mm, sc.duration_min,
            dt_min=sc.dt_min)

        warnings = routing.forecast_network(
            self.dom, self.settlements, self.net, field, shape,
            sc.soil_moisture, dt_min=sc.dt_min)

        # order by unit discharge, the cross-catchment-comparable severity
        ordered = sorted(
            warnings.values(),
            key=lambda w: -w["unit_discharge_m3s_km2"])

        return {
            "scenario": {**asdict(sc), "label": sc.label()},
            "domain": self.dom.meta,
            "settlements": ordered,
            "worst": ordered[0]["alert"] if ordered else "GREEN",
        }


# --------------------------------------------------------------------------
if __name__ == "__main__":
    import json
    eng = Engine()
    print(f"loaded {len(eng.settlements)} settlements on {eng.dom.dem.shape} DEM")
    res = eng.run(Scenario(total_mm=110, centre="Kedarnath", soil_moisture=0.6))
    print("scenario:", res["scenario"]["label"])
    for w in res["settlements"]:
        print(f'  {w["settlement"]:14s} {w["alert"]:7s} '
              f'{w["peak_discharge_m3s"]:8.1f} m3/s  lead {w["lead_time_min"]:5.0f} min')
