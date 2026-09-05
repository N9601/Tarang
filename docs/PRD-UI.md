# Tarang — UI Product Requirements Document

**The Tarang dashboard and field interfaces.**
SIH 2026 · SIH26192 · Team Prahari
Companion to `docs/PRD.md`. Status: living document.

---

## 1. Purpose and principles

The UI has one job: **let a person see how much water is coming, where, and how
long they have — fast enough to act.** Everything else is secondary.

Design principles:
- **Legible under stress.** Read at a glance in a control room at 2 a.m. Colour
  and number first, prose second.
- **Lead time is the hero metric.** Minutes-to-peak is what turns a forecast
  into an evacuation. It is never buried.
- **Honest severity.** Bands are physical (unit discharge), consistent, and
  never inflated for effect.
- **Works on the two screens that matter:** a control-room desktop and a field
  officer's phone.
- **Degrades to offline.** The control-room view must render on a local box with
  no internet.
- **No decoration that costs clarity.** Minimal, dark, dense-but-calm.

---

## 2. UI users and their contexts

| User | Device / setting | Primary need |
|---|---|---|
| DDMO / control-room operator | Desktop or wall display, dark room, monsoon night | Valley status at a glance; drill into any settlement; issue an alert |
| SDMA state operator | Multi-monitor EOC | Multi-catchment roll-up; audit trail |
| Field volunteer (Aapda Mitra) | Phone, sun glare, weak signal | Their village's alert, lead time, in local language |
| Reviewer / evaluator | Laptop | Reproduce a forecast; see the method behind a number |

---

## 3. Screens and views

### 3.1 Valley Dashboard *(built — desktop)*
The default view. One valley, all settlements.
- **Header**: product name, catchment name, problem-statement tag.
- **Scenario panel** (left): rain depth, duration, storm centre, antecedent soil
  moisture, Run button, run status/latency.
- **Status banner**: worst band across the valley + a one-line summary
  (e.g. "RED alert. 1 settlement at severe risk").
- **Settlement cards** (grid): one per settlement, colour-coded left border and
  band chip; shows peak discharge, **lead time**, catchment area, unstable-slope
  %. Click to select.
- **Hydrograph panel**: discharge-over-time curve for the selected settlement,
  peak marked, with a caption (peak value, time to peak, lead time, message).

### 3.2 Map view *(planned — Phase 1)*
The single biggest UI gap. Settlements are currently cards, not geography.
- Basemap (terrain/hillshade) of the catchment.
- Settlement markers coloured by band; size or halo by population at risk.
- Optional overlays: stream network, catchment boundary of the selected node,
  storm cell footprint.
- Click a marker → the same settlement detail as a card.
- Time scrubber: animate the flood wave moving downstream over the forecast
  horizon (this is the "wall of water travelling down the valley" made visible).

### 3.3 Settlement detail *(partly built)*
Everything about one settlement: hydrograph, band, lead time, catchment
summary (area, relief, time of concentration, mean slope), landslide profile,
and — when delivery exists — the alert status (drafted / sent / acknowledged).

### 3.4 Live / operations view *(planned — Phase 2)*
Not a scenario — the current real state.
- Live rainfall feed status, last update time.
- Sensor tier health (which stage/soil sensors are reporting).
- Active alerts and their delivery/acknowledgement state.
- An event log / audit trail.

### 3.5 Field / mobile view *(planned — Phase 3)*
A single screen for one village: band, **minutes left**, what to do, in the
local language; works on a weak connection; large touch targets.

---

## 4. Component specs (current dashboard)

- **Slider control**: label + live value readout (e.g. "110 mm"), coarse steps
  suited to quick scenario sweeps.
- **Settlement card**: band chip (RED/ORANGE/YELLOW/GREEN), name, four metric
  rows (peak discharge, lead time, catchment, unstable slope), selected state
  outline.
- **Status banner**: background tinted to the worst band; summary + scenario
  label.
- **Hydrograph canvas**: axes (discharge vs time), filled area under the curve in
  the band colour, peak marker, caption line. Redraws on selection.

---

## 5. Interaction flows

**Run a scenario (built):**
1. Operator sets rain depth / duration / centre / soil moisture.
2. Clicks Run → POST `/api/run`.
3. Banner, cards, and hydrograph update; latency shown ("Done in 273 ms").
4. Operator clicks any card → hydrograph switches to that settlement.

**Issue an alert (planned):**
1. Operator selects a RED/ORANGE settlement.
2. Reviews the drafted CAP message (settlement, band, lead time, guidance).
3. **Confirm-before-send** → SACHET; delivery state returns to the card.

---

## 6. Visual design system

- **Alert palette (semantic, fixed):**
  RED `#e5484d` severe · ORANGE `#f5a524` significant ·
  YELLOW `#e9d54a` minor · GREEN `#30a46c` none. These map 1:1 to the model's
  unit-discharge bands and must never be repurposed for decoration.
- **Surface (dark, control-room first):** bg `#0f1115`, panel `#171a21`,
  lines `#262b36`, ink `#e7ebf2`, dim `#8b93a3`, accent `#4a90d9`.
- **Typography:** system UI stack; tabular figures for all numbers so columns of
  discharge/lead-time align.
- **Layout:** left control rail + main results area on desktop; single column on
  mobile.
- **Light mode:** a light palette for daytime field use is planned; the control
  room stays dark by default.

---

## 7. Data / API contract the UI depends on

- `GET /api/settlements` → domain metadata + settlement summaries (name,
  lat/lon, catchment, time of concentration, etc.). Used to populate the centre
  selector and (future) map.
- `POST /api/run` `{total_mm, duration_min, radius_km, centre, soil_moisture}`
  → `{scenario, domain, settlements[], worst}`; each settlement carries band,
  peak discharge, lead time, unit discharge, unstable-slope %, and the
  **hydrograph array** the chart draws.
- *(planned)* `GET /api/live` for the operations view; `POST /api/alert` for
  delivery.

The UI does **no modelling**; it only renders what the engine returns.

---

## 8. States

Every view must handle: **loading** (run in progress, show latency intent),
**empty** (no forecast yet — the current "Set a storm and run" banner),
**error** (feed/engine failure — say so plainly, never a blank screen), and
*(planned)* **stale/offline** (last-good data with a visible timestamp and a
"data is N minutes old" warning).

---

## 9. Accessibility and responsiveness

- Never rely on colour alone: every band also shows its **text label**.
- Contrast targets for control-room and sunlight legibility.
- Keyboard operable; screen-reader labels on controls and cards.
- Responsive down to a phone for the field view; large touch targets.
- Localisation: Hindi + local languages for anything a villager reads.

---

## 10. Current implementation vs target

| Area | Now | Target |
|---|---|---|
| Valley dashboard | **built**, desktop, dark | + light mode, polish |
| Settlement cards + hydrograph | **built** | + alert status when delivery exists |
| Scenario controls | **built** | + saved/preset scenarios for drills |
| Map view | **missing** | Phase 1 — the priority gap |
| Live/ops view | **missing** | Phase 2 |
| Mobile field view | **missing** | Phase 3 |
| Alert issue flow | **missing** | Phase 2 (confirm-before-send) |
| Localisation | **missing** | Phase 3 |
| Framework | none (plain HTML/CSS/JS, offline-safe) | keep minimal; add a light map lib only if it stays offline-capable |

---

## 11. UI roadmap

1. **Map view** with band-coloured markers, stream/catchment overlays, and a
   time scrubber that animates the wave downstream.
2. **Alert issue flow** with confirm-before-send and delivery status.
3. **Live/ops view**: feed and sensor health, active alerts, audit log.
4. **Mobile field view**, multilingual.
5. **Light mode** and accessibility hardening.

---

## 12. Open questions

- Map library: MapLibre (capable, heavier) vs a lightweight SVG valley schematic
  (fully offline, less zoom)? Offline capability is the deciding constraint.
- Wall-display mode (auto-rotating, no interaction) for a 24/7 control room —
  needed for the pilot?
- How much of the "why" (method behind a number) to surface in-UI for reviewers
  vs keep in docs?
