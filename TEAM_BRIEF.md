# Tarang — Team Brief

**Read this first.** One document to understand the project, run it, and present
it. Plain language; deeper detail is linked at the end.

Project: **Tarang** · Problem statement: **SIH26192** · Team: **Prahari**
Repo: **github.com/N9601/Tarang**

---

## 1. The one-liner

> Himalayan flash floods aren't a forecasting problem — they're a **lead-time
> problem**. The rain gets measured; what's missing is turning that rain into
> "how much water is coming to *this village*, and in how many minutes."
> **Tarang is that missing step.**

Say this and nothing else if you have ten seconds.

---

## 2. The problem (why this matters)

- **2013 Kedarnath:** ~5,700 dead. The rain was measured. The gap was the hours
  between measurement and the people standing in the valley.
- **2026 Trishuli (Nepal), last month:** a glacier collapse, 700+ dead, and a
  joint early-warning system that never fired because it was tuned only for
  monsoon floods.

Both were failures of the *last step*, not the measurement. That's the gap Tarang
attacks.

---

## 3. What Tarang does

You give it rainfall over a mountain valley. It gives you, **per settlement**:
- **peak discharge** (how big the flood is, in m³/s),
- **lead time** (how many minutes until the peak arrives),
- a **colour-coded alert** (RED / ORANGE / YELLOW / GREEN),
- and a **landslide risk** number for the slopes above.

It does this by **modelling the terrain physically** — not by pattern-matching
past floods. That's the key strength: it works on valleys with *no flood record*,
which is almost all of them.

---

## 4. How it works (in five plain steps)

1. **Read the mountain.** Take an elevation map, fix sensor pits so water can
   flow, and work out where every drop drains. → each village's catchment.
2. **Rain → runoff.** Not all rain becomes flood; wet soil floods more than dry.
   We use the standard SCS Curve Number method, adjusted for how wet the ground
   already is.
3. **Runoff → a flood curve.** Convert that into a discharge-over-time curve
   (rise, peak, fall) using standard hydrology (Kirpich + unit hydrograph).
4. **Route down the valley.** A town floods from *everyone's* rain upstream, not
   just its own. We route the water down the channel network with travel-time
   delays. (This fixed a real bug where a town read GREEN while 1,000 m³/s was
   heading for it.)
5. **Band and alert.** Turn the peak into a severity colour and a lead time.

Every step is a **published, citable method** — no black box. A hydrologist on
the panel can audit it.

---

## 5. The two proofs that win the pitch

### Proof 1 — We reproduce the 2013 Kedarnath disaster
Run `python hindcast.py`. Two cases:
- **Raw satellite rain → GREEN.** We're *honest*: satellite data (GPM IMERG)
  smooths the cloudburst, so satellite-alone under-warns.
- **Gauge-anchored (the real 325 mm) → Kedarnath RED, 1,100 m³/s, 160 min lead;
  Gaurikund RED; Sonprayag ORANGE.** The disaster is reproduced with ~2.5 hours
  of warning — **and we changed no thresholds, only corrected the rain to the
  ground truth.**

### Proof 2 — We catch the flood a rainfall model can't (the Trishuli lesson)
Run `python glof.py`. A glacial-lake burst (no rain at all) that rainfall models
report as GREEN:
- **Kedarnath (at the source): RED, 0 min warning** — you can't save the source.
- **Downstream: 20 min → 3.7 hours of lead** — Gaurikund 20 min, Sonprayag
  31 min, Rudraprayag 226 min.

That's the exact lesson of 2013 *and* Trishuli 2026: the source gets no warning,
but every town downstream gets time — time that, both times, nobody used because
nothing watched the source.

**The honest story:** Tarang reproduces the *rainfall* flood, admits satellite
alone under-warns, and separately catches the *lake-burst* flood. We don't
pretend one model does everything — and that honesty is a strength.

---

## 6. What's built vs what's future

**Built and working (on real data):**
- Full physical engine (terrain, hydrology, valley routing, landslide risk).
- Live NASA satellite rainfall ingestion (GPM IMERG).
- The 2013 hindcast + calibration.
- The glacial-lake-burst (GLOF) trigger.
- A web dashboard: storm sliders, a **map of the valley with the flood wave
  animated downstream**, per-settlement cards, discharge graphs.
- **CAP alert generation** — the exact standard message NDMA's SACHET system
  broadcasts.

**Deliberately future (say this confidently — it's maturity, not a gap):**
- Real-time IMD feeds, CWC gauges, GSI landslide maps → need government
  data-sharing; we run on free open data instead.
- Actual alert *sending* via SACHET → we generate the message; deployment is
  one authenticated API call.
- Physical LoRa sensors → costed, described, not built for the demo.

---

## 7. How to run it

Everything runs on a laptop. Inside WSL (the `pyro` Ubuntu):

```bash
cd /mnt/c/Users/Owner/Documents/Projects/SIH2026/tarang

# the dashboard (open http://127.0.0.1:8081)
python3 app/server.py

# the command-line proofs
cd tarang
python3 hindcast.py     # the 2013 reproduction
python3 glof.py         # the lake-burst trigger
python3 engine.py       # a quick scenario
```

The 2013 rainfall is cached in the repo, so the hindcast runs offline with no
login. Live rainfall (`rainfall.py`) needs a free NASA Earthdata login in
`~/.netrc`.

---

## 8. The 3-minute demo script

1. **(20s) The hook.** "5,700 died at Kedarnath in 2013; 700 in Nepal last
   month. The rain was measured both times. The gap was the last step —
   warning the village. That's what we built."
2. **(40s) The dashboard.** Open it. Set a storm on Kedarnath, hit Run.
   "In 270 milliseconds: Kedarnath RED, and here's the flood wave moving down
   the valley." Hit **Play wave**.
3. **(50s) Proof 1.** Run `hindcast.py`. "Fed the real 2013 rain, Tarang raises
   a RED alert for Kedarnath with 160 minutes of warning. And we're honest —
   raw satellite data under-warns; we show exactly why."
4. **(40s) Proof 2.** Run `glof.py`. "The 2013 lake-burst — no rain, so a
   rainfall model sees nothing. Tarang catches it and gives downstream towns up
   to 3.7 hours. Same failure that killed 700 in Nepal last month."
5. **(20s) The last mile.** Click **Show alert (CAP)**. "This is the exact
   message NDMA's SACHET already broadcasts to phones. Deployment is one API
   call — not a new siren network."
6. **(10s) Close.** "Free open data, physical model, works on ungauged valleys.
   Ready to pilot with the Uttarakhand disaster authority."

---

## 8a. Likely judge questions (and answers)

- **"Isn't this just a rain threshold?"** No — it routes water down the valley,
  so downstream towns are warned about upstream rain. We show the bug that proves
  it: a lumped model called a town GREEN while 1,000 m³/s was inbound.
- **"Satellite rain is inaccurate in the Himalaya."** Correct, and we say so
  openly — that's Proof 1's whole point. We anchor to the gauge ground truth.
- **"How is it calibrated without gauge data?"** The 2013 hindcast against a
  known outcome, plus a low-cost sensor tier for spot checks. All methods are
  published, not fitted.
- **"How do people actually get the alert?"** CAP → NDMA SACHET, which already
  reaches phones. We generate the standard message; we don't rebuild the pipe.
- **"Does it work outside Kedarnath?"** Yes — it's physical, so any valley with
  an elevation map. Kedarnath is the demo because the outcome is known.

---

## 9. What's in the repo (file map)

```
tarang/           the engine (pure logic, no web)
  terrain.py      elevation -> flow -> catchments
  hydrology.py    rain -> runoff -> flood curve -> landslide risk
  routing.py      route the flood down the valley network
  predict.py      the valley + its settlements
  engine.py       one clean entry point: Engine().run(Scenario(...))
  rainfall.py     live NASA GPM IMERG satellite rainfall
  hindcast.py     the 2013 Kedarnath reproduction  <- Proof 1
  glof.py         the glacial-lake-burst trigger    <- Proof 2
  cap.py          the SACHET-ready alert message
data/             real Mandakini DEM, settlements, cached 2013 rain
app/
  server.py       the web backend (Flask)
  static/index.html  the dashboard
docs/
  PRD.md          full product requirements
  PRD-UI.md       UI requirements
  RESOURCES.md    what a full deployment would need
  hindcast_2013.md  the recorded 2013 facts we calibrate against
NEEDED.txt        checklist (all prototype items done)
SUBMISSION.md     the SIH idea-submission draft
```

---

## 10. Suggested talking points per person

Whoever presents, split it so each person owns a piece:
- **Person A — the problem & the pitch:** sections 1, 2, and the demo hook.
- **Person B — how it works:** sections 3, 4 (the five steps), the map demo.
- **Person C — the proofs:** section 5 (run hindcast.py and glof.py live).
- **Person D — the last mile & future:** the CAP alert, SACHET, deployment plan,
  and fielding the judge questions in 8a.

Everyone should be able to give the one-liner in section 1.

---

## 11. Read more

- Full product detail → [docs/PRD.md](docs/PRD.md)
- UI detail → [docs/PRD-UI.md](docs/PRD-UI.md)
- The 2013 facts we calibrate against → [docs/hindcast_2013.md](docs/hindcast_2013.md)
- What a real deployment needs → [docs/RESOURCES.md](docs/RESOURCES.md)
- The idea submission → [SUBMISSION.md](SUBMISSION.md)
