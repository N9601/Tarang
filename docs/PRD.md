# Tarang — Product Requirements Document

**Flash-flood and landslide early warning for Himalayan catchments.**
SIH 2026 · Problem Statement SIH26192 · Team Prahari
Status: living document · Owner: Team Prahari

---

## 1. Summary

Himalayan flash floods are not primarily a forecasting problem. They are a
**lead-time problem**. The rain is usually measured; what is missing is the step
that converts rain falling on a slope into a discharge figure at a named
settlement at a named minute, in time for people to move.

Tarang is that step. It takes a rainfall field over a Himalayan catchment and
returns, per settlement, the **peak discharge**, the **minute the peak arrives**,
and a **colour-coded alert**, by modelling the terrain physically rather than
pattern-matching past floods. Because the model is physical, it works on
catchments with no flood record — which is most of them.

The June 2013 Kedarnath disaster killed roughly 5,700 people; the August 2026
Trishuli (Nepal) glacier-collapse flood killed 700+ with essentially zero
warning downstream. In both, the gap was the hours between measurement and the
people standing in the valley. Tarang targets exactly that gap.

---

## 2. Goals and non-goals

### Goals
- Convert observed/forecast rainfall into **per-settlement discharge and lead
  time**, valley-wide, in under a second per run.
- Model the **valley as a routed network**, so a downstream town is warned about
  water generated upstream, not only its own local rain.
- Serve a **landslide co-hazard** signal from the same terrain and rainfall.
- Be **inspectable end to end** — every stage is a published hydrological
  method, no fitted black box — so a domain reviewer can audit it.
- Run on **free, open data** with **no per-use licence cost**.
- Degrade gracefully: usable with satellite rain alone; better with ground
  sensors; never dependent on a single sensor that a flood can destroy.

### Non-goals
- **Predicting cloudbursts.** Tarang acts on rain that has already been
  observed or forecast by IMD; it does not attempt convective nowcasting.
- Replacing NDMA's alert channel. Tarang **feeds** SACHET rather than building a
  parallel siren network.
- A general-purpose GIS. It does one job: settlement-level flood/landslide lead
  time in mountain catchments.

---

## 3. Users and personas

| Persona | Context | What they need from Tarang |
|---|---|---|
| **District Disaster Management Officer (DDMO)** | District control room, desktop/large screen, monsoon night | At-a-glance valley status, which settlements are RED and how long they have, one-click to issue an alert |
| **State EOC operator (SDMA)** | State emergency operations centre, multi-district | Roll-up across catchments, drill into any valley, audit trail |
| **Block/village-level volunteer (Aapda Mitra)** | Field, mobile phone, patchy network | The alert for their own village, in local language, with the number of minutes left |
| **Hydrologist / reviewer** | Evaluation, validation | Transparent methods, the ability to reproduce a forecast, calibration provenance |
| **System operator (us)** | Ops | Health of data feeds and sensors, model runs, delivery confirmations |

---

## 4. Product scope

### 4.1 Capabilities (what the product does)
1. **Terrain conditioning** of a DEM into a routable surface.
2. **Catchment delineation** per settlement from its pour point.
3. **Rainfall-to-runoff** via SCS Curve Number, adjusted for antecedent soil
   moisture.
4. **Runoff-to-hydrograph** via time of concentration and a unit hydrograph.
5. **Valley routing** — lag-and-route translation of each upstream hydrograph
   downstream, so discharge accumulates correctly.
6. **Severity banding** by unit discharge (comparable across catchment sizes).
7. **Landslide factor-of-safety** over the same terrain and moisture.
8. **Scenario runs** (depth, duration, storm centre, antecedent moisture) for
   planning and drills.
9. **Dashboard** to drive scenarios and read results.
10. *(planned)* **Live rainfall ingestion**, **alert delivery**, **ground-sensor
    assimilation**, and a **non-rainfall trigger path** (GLOF / landslide-dam
    burst).

### 4.2 Out of scope (this cycle)
Convective nowcasting; multi-hazard beyond flood+landslide; nationwide rollout;
production-grade auth/multi-tenant EOC software.

---

## 5. Functional requirements

### FR-1 Terrain engine
- FR-1.1 Fill depressions with priority-flood + epsilon so every cell drains.
- FR-1.2 D8 flow direction and flow accumulation.
- FR-1.3 Stream network by accumulation threshold.
- FR-1.4 Per-settlement catchment mask from a snapped pour point.
- FR-1.5 Flow length and slope for time of concentration.
- FR-1.6 Cache terrain products to disk; a warm run must be sub-second.

*Status: **built** (tarang/terrain.py, predict.py).*

### FR-2 Hydrology
- FR-2.1 Spatially varying curve number from slope, elevation, land cover.
- FR-2.2 Antecedent-moisture adjustment (AMC I–III) driven by soil moisture.
- FR-2.3 SCS-CN runoff depth from cumulative rainfall.
- FR-2.4 Kirpich time of concentration; triangular unit hydrograph; convolution
  to a discharge hydrograph.
- FR-2.5 Infinite-slope factor of safety for shallow landsliding.

*Status: **built** (tarang/hydrology.py). Curve numbers are literature/heuristic
defaults, not calibrated — see §11.*

### FR-3 Valley routing
- FR-3.1 Derive the upstream/downstream tree from catchment masks.
- FR-3.2 Assign each node only its incremental area (no double counting).
- FR-3.3 Channel travel time from a kinematic-wave celerity.
- FR-3.4 Lag-and-route each upstream hydrograph downstream and sum.

*Status: **built** (tarang/routing.py). This fixed the failure where a lumped
per-village model reported GREEN for a town with 1,000+ m³/s inbound.*

### FR-4 Rainfall input
- FR-4.1 Accept a spatially explicit storm (Gaussian cell + temporal shape) for
  scenarios. **built.**
- FR-4.2 Ingest **IMD gridded rainfall** (observed) and **NASA GPM IMERG**
  (satellite, near-real-time). **planned.**
- FR-4.3 Accept IMD **forecast** fields for forward lead time. **planned.**

### FR-5 Soil moisture input
- FR-5.1 Accept a scalar/field moisture value. **built** (scenario input).
- FR-5.2 Ingest ground **soil-probe** telemetry (sensor tier). **planned.**
- FR-5.3 Fall back to **satellite soil moisture** (e.g. SMAP) when no probes.
  **planned.**

### FR-6 Landslide co-hazard
- FR-6.1 Per-catchment unstable-slope fraction from factor of safety. **built.**
- FR-6.2 Blend with **GSI landslide susceptibility** inventory. **planned.**

### FR-7 Alerting and delivery
- FR-7.1 Severity band + message per settlement. **built.**
- FR-7.2 Emit **CAP** (Common Alerting Protocol) messages. **planned.**
- FR-7.3 Deliver via **NDMA SACHET** (cell broadcast reach). **planned.**
- FR-7.4 Operator confirm-before-send with an audit trail. **planned.**

### FR-8 Non-rainfall trigger (post-Trishuli 2026)
- FR-8.1 A **source-term interface**: inject an input hydrograph at any node
  regardless of what generated it. **planned** (routing half is already
  trigger-agnostic).
- FR-8.2 Trigger from a **glacial-lake-outburst / dam-break volume**. **planned.**
- FR-8.3 Trigger from a **seismic collapse signal** (an Ms-class event upstream
  precedes the wave by an order of magnitude in time). **planned/research.**

### FR-9 Dashboard
See the separate **UI PRD** (`docs/PRD-UI.md`).

---

## 6. System architecture

```
   Data sources                Core engine                 Delivery
   ------------                -----------                 --------
   DEM (Cartosat/SRTM) ---.
   IMD gridded rain -------+--> [ terrain ] -> [ hydrology ] -> [ routing ]
   GPM IMERG satellite ----|         |              |              |
   Soil probes / SMAP -----'         v              v              v
   GSI landslide inv. ----------> per-settlement peak Q, lead time, band
   Glacial-lake / seismic ------------------^ (source term)        |
                                                                   v
                                                     CAP -> NDMA SACHET -> phones
                                                        \-> dashboard (EOC)
```

- The heavy terrain work runs **once** and is cached; the warning loop runs in
  well under a second so a fresh forecast is available the moment new data lands.
- The engine is a library (`tarang/`) with a thin web layer (`app/`); nothing in
  the web layer does modelling.

---

## 7. Data requirements

| Data | Purpose | Source | Status |
|---|---|---|---|
| Digital elevation model | The whole terrain chain | Open global (SRTM/Copernicus 30 m); ideally Cartosat/ALOS higher-res | **have** Mandakini; need per-target |
| Settlement list (name, lat/lon, population) | Pour points, exposure | Census / LGD / SDMA | **have** 8 for Mandakini; need full |
| Observed rainfall (gridded) | Drive runoff now | **IMD** gridded product | **planned** |
| Satellite rainfall (near-real-time) | Fill gaps / remote catchments | **NASA GPM IMERG** (Earthdata) | **planned** |
| Rainfall forecast | Forward lead time | IMD forecast fields | **planned** |
| Soil moisture | Antecedent condition (AMC) | Ground probes; **SMAP** fallback | **planned** |
| Land cover / soil group | Curve number | Bhuvan / NRSC LULC, soil maps | **planned** (heuristic today) |
| Landslide susceptibility | Landslide co-hazard | **GSI** national inventory | **planned** |
| Stream-gauge discharge | Calibration / validation | **CWC** flood forecasting network | **planned** (most catchments ungauged) |
| 2013 Kedarnath event record | Hindcast calibration | Post-event assessments, IMD records | **planned** — highest-value item |
| Glacial-lake inventory | GLOF trigger | ICIMOD / NRSC | **planned** |

---

## 8. The model (physical basis)

Every stage is a standard, citable method (see §16), applied per catchment on
the real DEM:

1. **Priority-flood depression filling (with epsilon)** — took our largest
   delineated catchment from 63 km² to 3,908 km².
2. **D8 flow routing** — upstream area for every cell; reversed for a
   settlement's catchment.
3. **SCS Curve Number** — rainfall depth → runoff depth, adjusted for antecedent
   moisture. The step naive models get wrong by treating 100 mm of rain as
   100 mm of flood.
4. **Kirpich + triangular unit hydrograph** — runoff volume → a discharge curve
   (rise, peak, recession).
5. **Lag-and-route channel translation** — the fix for the lumped-model failure:
   a downstream town floods from everyone's rain, not its own.
6. **Infinite-slope factor of safety** — the landslide co-hazard, driven by the
   same moisture.

---

## 9. Non-functional requirements

- **Latency:** warm forecast < 1 s per valley (met: ~270 ms on Mandakini).
- **Freshness:** re-run automatically whenever new rainfall/sensor data lands.
- **Reliability:** no single point of failure that a flood can physically
  destroy; a channel-bed sensor that is swept away before transmitting is worse
  than none, so sensors sit on valley walls above design flood level.
- **Offline/edge:** the dashboard and engine run on a local box in a district
  control room with no internet; satellite/cell feeds sync when available.
- **Cost:** open data, single-vendor domestic hardware, no licence fees.
- **Auditability:** every forecast reproducible from its inputs.
- **Localisation:** alerts in Hindi and local languages (delivery layer).

---

## 10. Hardware / sensor tier

A **check** on the forecast, not its driver (the forecast must stand on rainfall
alone). Ultrasonic river-stage sensors on LoRa, plus soil-moisture probes, solar
+ battery, sourced entirely from Indian suppliers (a costed single-vendor BOM
already exists). Key design rule from the Trishuli post-mortem: **mount above
design flood level** so the instrument survives long enough to transmit.

---

## 11. Known gaps and honest limitations

- **Calibration.** Curve numbers and routing coefficients are literature
  defaults, not values fitted to Himalayan catchments. Mitigation: the **2013
  Kedarnath hindcast** — tuning against a known outcome is the strongest
  possible validation and the single highest-value next task.
- **Ungauged validation.** Most catchments have no stream gauge. Mitigation: the
  sensor tier provides spot ground truth.
- **Last mile.** A discharge number that never reaches a villager is a paper.
  Mitigation: SACHET integration rather than a parallel channel.
- **Rain-only trigger.** Tarang would have missed the Trishuli glacier collapse
  entirely. Mitigation: the source-term interface (FR-8).
- **Land cover.** Curve number is currently heuristic from slope/elevation;
  real LULC/soil layers will improve it.

---

## 12. Milestones and phasing

**Phase 0 — Core (DONE).** Terrain, hydrology, routing, landslide FoS, scenario
engine, minimal dashboard, on real Mandakini data.

**Phase 1 — Credibility.**
- 2013 Kedarnath hindcast + calibration.
- Map view in the UI.
- Live rainfall (IMD + GPM IMERG).

**Phase 2 — System.**
- Soil-moisture ingestion (SMAP + probes).
- CAP + SACHET alert delivery with operator confirm.
- GSI landslide inventory blend.

**Phase 3 — Resilience.**
- Source-term interface + GLOF/seismic trigger path.
- Sensor tier field build.
- Multi-catchment rollout, mobile field app.

---

## 13. Success metrics

- **Lead time delivered** per settlement (minutes between alert and peak) —
  primary.
- **Hindcast accuracy** on 2013 Kedarnath (peak timing and magnitude vs record).
- **False-alarm / miss rate** against observed events once calibrated.
- **End-to-end alert latency** (data landing → phone).
- **Coverage** (settlements with a delineated catchment and a delivery path).

---

## 14. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| No calibration data for ungauged catchments | Model credibility | 2013 hindcast; sensor spot checks |
| IMD/CWC/SACHET data access requires partnership | Blocks live operation | Early SDMA/NDMA engagement; run on GPM IMERG (open) meanwhile |
| Sensors destroyed by the event | Loss of ground truth mid-event | Mount above flood level; forecast never depends on them |
| Rain-only blind spot (GLOF) | Missed disasters like Trishuli | Source-term trigger path |
| Scope creep into a full GIS | Never ships | Hold the non-goals in §2 |

---

## 15. Open questions

- Which target catchments beyond Mandakini for the pilot? (Uttarakhand SDMA
  input.)
- Partnership path for IMD/CWC/SACHET access — via SDMA or directly?
- Edge box vs cloud for the district deployment?
- DEM resolution: is open 30 m enough, or is Cartosat needed for the narrow
  gorges?

---

## 16. References

- O'Callaghan & Mark (1984) — D8 flow direction
- Barnes, Lehman & Mulla (2014) — priority-flood depression filling
- USDA NRCS TR-55 — SCS Curve Number runoff method
- Kirpich (1940) — time of concentration for small watersheds
- NDMA guidelines on flash-flood and landslide risk; NDMA **SACHET** (CAP)
- Central Water Commission flood forecasting network
- NASA **GPM IMERG**; **IMD** gridded rainfall products
- Geological Survey of India landslide susceptibility mapping
- Post-event assessments: June 2013 Uttarakhand; August 2026 Trishuli (Nepal)
