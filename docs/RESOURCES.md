# Tarang — Resources still needed to complete the project

What stands between the working core (built) and a deployable early-warning
system. Compiled from the full project history. Grouped, with why each matters
and how to get it.

Legend: **[free]** open/no-cost · **[access]** needs a request/partnership ·
**[₹]** costs money · **[skill]** a person/skill · **[P1/P2/P3]** phase.

---

## A. Data

1. **Higher-resolution DEM for target catchments** [free/₹] [P1]
   Have: open ~30 m for Mandakini. Want: Cartosat / ALOS PALSAR for the narrow
   gorges where 30 m is coarse. *Why:* channel width and relief drive routing.
   *Get:* Bhoonidhi / ISRO; open Copernicus DEM as fallback.

2. **Live observed rainfall — IMD gridded** [access] [P1]
   *Why:* drives runoff in real time instead of scenarios. *Get:* IMD data
   supply, likely via SDMA.

3. **Satellite rainfall — NASA GPM IMERG** [free] [P1]
   *Why:* near-real-time, open, covers remote catchments; the fallback that lets
   Tarang run without IMD access. *Get:* free NASA **Earthdata** account.

4. **Rainfall forecast fields (IMD)** [access] [P2]
   *Why:* forward lead time beyond "rain already observed". *Get:* IMD.

5. **Soil moisture** [free + ₹] [P2]
   *Why:* antecedent condition (AMC) — a saturated slope behaves nothing like a
   dry one. *Get:* **SMAP** satellite (free) now; ground probes (₹) later.

6. **Land cover + soil group maps** [free] [P1]
   *Why:* real curve numbers instead of the current slope/elevation heuristic.
   *Get:* Bhuvan / NRSC LULC; NBSS soil maps.

7. **Full settlement database (name, lat/lon, population)** [access/free] [P1]
   Have: 8 for Mandakini. *Why:* pour points + exposure counts. *Get:* Census /
   LGD directory / SDMA.

8. **GSI landslide susceptibility inventory** [access] [P2]
   *Why:* blends with our factor-of-safety for a credible landslide layer.
   *Get:* Geological Survey of India.

9. **CWC stream-gauge discharge** [access] [P1]
   *Why:* the only direct calibration/validation ground truth. *Get:* Central
   Water Commission (most catchments are ungauged — hence item 10).

10. **2013 Kedarnath event record** [free/access] [P1 — highest value]
    Rainfall record + observed discharge/damage timeline. *Why:* the hindcast is
    the single strongest validation — "we ran the real disaster and got N minutes
    of warning" beats any architecture slide. *Get:* post-event assessment
    reports, IMD archives, published papers.

11. **Glacial-lake inventory** [free/access] [P3]
    *Why:* the GLOF / dam-break trigger path (the Trishuli-2026 blind spot).
    *Get:* ICIMOD, NRSC.

---

## B. Hardware / sensor tier  [₹] [P3]

A **check** on the forecast, not its driver. A costed single-vendor (India)
BOM already exists. Components:
- Ultrasonic river-**stage** sensors
- **Soil-moisture** probes
- **LoRa** radio modules + a gateway
- Microcontroller boards + enclosures (IP-rated)
- **Solar panel + battery** per node
- SIM/backhaul for the gateway

Design rule (from the Trishuli post-mortem): **mount above design flood level**
so a node survives long enough to transmit. Needs someone with embedded/LoRa
skill (§D) and a small budget for a pilot cluster.

---

## C. Software, infrastructure, delivery

1. **NDMA SACHET integration (CAP)** [access] [P2]
   *Why:* the last mile — cell-broadcast reach without building a parallel
   channel. *Get:* NDMA partnership; emit CAP messages.

2. **Compute/hosting** [free→₹] [P1]
   A small always-on box: a cloud VM, or an **edge box** in the district control
   room for offline operation. Decide edge vs cloud (open question in PRD §15).

3. **Live data pipeline / scheduler** [free] [P1]
   Cron/queue to pull rainfall + sensor feeds and re-run the engine on new data.

4. **Map tiles / basemap for the UI** [free] [P1]
   Offline-capable terrain/hillshade tiles for the map view. *Constraint:* must
   work offline in a control room.

5. **Alert templates + localisation** [skill] [P3]
   Hindi + local-language message templates for delivery.

---

## D. People / skills

1. **Embedded / IoT engineer** [skill] — the LoRa sensor tier (§B).
2. **Frontend / GIS-viz** [skill] — the map view, live view, mobile field app.
3. **Backend / DevOps** [skill] — live feeds, scheduler, hosting, delivery.
4. **Hydrology / GIS validator** [skill] — calibration, the 2013 hindcast,
   sanity against gauge data. Can be an advisor rather than full-time.

*(Current team covers the core modelling and the dashboard.)*

---

## E. Partnerships / approvals / accounts

| Need | For | Cost |
|---|---|---|
| NASA **Earthdata** account | GPM IMERG rainfall, SMAP | free — do this first |
| **Bhoonidhi / Bhuvan (ISRO)** | DEM, LULC | free registration |
| **IMD** data supply | observed + forecast rainfall | access via SDMA |
| **CWC** | gauge discharge for calibration | access |
| **GSI** | landslide inventory | access |
| **NDMA** | SACHET alert delivery | partnership |
| **Uttarakhand SDMA** | pilot catchments, deployment, data brokering | partnership |
| **ICIMOD / NRSC** | glacial-lake inventory | access |

---

## F. Calibration / validation (the credibility work)  [P1]

- **2013 Kedarnath hindcast** — tune curve numbers and routing coefficients
  against a known outcome (needs A-10).
- **Gauge comparison** where CWC data exists (needs A-9).
- **Sensor spot checks** for ungauged catchments (needs §B).
Without this, the model runs but its numbers are literature defaults, not
Himalaya-calibrated — the honest limitation called out in the PRD.

---

## Shortest path to "credible demo" (no money, no partnerships)

Everything here is **free** and unblocks the most valuable next step:

1. NASA **Earthdata** account → GPM IMERG live rainfall.
2. ISRO **Bhuvan/Bhoonidhi** → DEM + LULC for one more catchment.
3. Public **2013 Kedarnath** rainfall/damage records → the hindcast.
4. Build: live-rain ingestion, the hindcast calibration, and the **map view**.

That yields "Tarang ran the real 2013 disaster on live-style data and produced
N minutes of warning, shown moving down the valley on a map" — the strongest
possible SIH story, achievable before any partnership lands.
