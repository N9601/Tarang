# 2013 Kedarnath event — hindcast reference data

The recorded facts of the 16–17 June 2013 Kedarnath (Mandakini valley) disaster,
compiled for calibrating and validating Tarang (checklist item #3). Figures are
from peer-reviewed post-event assessments; sources at the bottom.

## Why this event is the right test

It was **two floods, two mechanisms** — which is exactly the distinction Tarang
is built around:

1. **A rainfall-driven flash flood** (16 June, through the evening). This is what
   Tarang's rainfall→runoff→routing chain is meant to hindcast.
2. **A glacial-lake-outburst flood (GLOF)** — the Chorabari/Chorabari moraine dam
   breached on the morning of 17 June. This is a **non-rainfall trigger**, the
   Trishuli-2026-type event our rainfall model would miss, and the case for the
   source-term trigger path (checklist #23).

Getting the rainfall flood right *and* showing the GLOF needs a separate trigger
is a stronger, more honest story than pretending one model catches both.

## Rainfall (the input to the rainfall hindcast)

| Figure | Value | Note |
|---|---|---|
| Kedarnath 24-hr rainfall, 16–17 Jun | **~325 mm** | gauge record |
| Chaurabari AWS, up to evening of 16 Jun | **~315 mm** | automatic weather station near the glacier |

**Calibration lever:** our live IMERG pull for the same window gave ~117 mm
basin-mean. The ratio to the ~325 mm gauge total (~2.5–3x) is the scale of the
satellite under-catch of this orographic cloudburst — the correction factor the
hindcast must account for, and the reason the raw-IMERG run banded GREEN.

## Timeline (what the model output should resemble)

| Time (IST) | Event |
|---|---|
| 16 Jun, evening | Rambara (on the Kedarnath route) washed away — first, rainfall-driven pulse |
| 17 Jun, ~06:45 | Chorabari Lake moraine dam breaches (GLOF), avalanche-triggered |
| 17 Jun, ~07:15 | Second flood pulse hits Kedarnath town |

## GLOF source term (the input to the trigger hindcast, #23)

| Figure | Value |
|---|---|
| Water released by the lake breach | **~6.1 × 10⁵ m³** (~0.61 million m³) |
| Average breach discharge | **~1,429 m³/s** |

This is a concrete input hydrograph for the source-term path: inject ~0.6 M m³ /
~1,400 m³/s at the Chorabari node and route it down to Kedarnath / Sonprayag /
Rudraprayag with the existing (trigger-agnostic) routing.

## Impact (validation targets, magnitude)

| Figure | Value |
|---|---|
| Presumed dead | ~5,700 (official); ~6,000 widely cited |
| Mandakini main channel width increase | ~+406% |
| Flash-flood debris-flow area increase | ~+575% |

## How each figure feeds the model

- **325 mm gauge total** → the corrected rainfall input (vs 117 mm raw IMERG) →
  drives the rainfall-flood hindcast; tune curve numbers / thresholds until the
  16 Jun pulse reproduces observed severity.
- **Timeline** → check the model's time-to-peak / lead-time against the real
  06:45 and 07:15 pulses.
- **GLOF volume + discharge** → the source-term input for #23.
- **Channel widening / deaths** → sanity on magnitude (catastrophic = RED).

## Sources

- Bhambri et al. (2016), *Devastation in the Kedarnath (Mandakini) Valley … 16–17
  June 2013*, Natural Hazards 80:1801 — rainfall, channel change, lake breach.
- *Lake outburst and debris flow disaster at Kedarnath, June 2013*, Landslides
  (2015) 10.1007/s10346-015-0584-3 — hydrometeorological triggering, timeline.
- Wikipedia, *Chorabari Lake* — breach volume and timing.
- Dialogue Earth, *Death of Chorabari lake* / *A decade after the floods* —
  timeline, 06:45 breach.
- IAS/JESS (2015), *heavy rainfall event around Kedarnath* — rainfall analysis.

(These are published figures gathered for calibration; they still want a second
check against the primary papers before any number goes into a submission.)
