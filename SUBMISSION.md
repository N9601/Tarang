# TARANG
### Flash Flood and Landslide Early Warning for Himalayan Catchments

**Problem Statement:** SIH26192
**Team:** Prahari
**Category:** Software

---

## 1. Idea and solution

Himalayan flash floods are not a forecasting problem. They are a lead time problem.

By the time a cloudburst upstream has become a wall of water, the village downstream
has between twenty minutes and two hours. India already measures the rain. What is
missing is the step that converts rain falling on a slope into a discharge figure at
a named settlement at a named minute.

Tarang is that step. It takes a rainfall field over a Himalayan catchment and returns,
per settlement, the peak discharge in cubic metres per second, the minute that peak
arrives, and a colour-coded alert. It does this by modelling the terrain itself rather
than by pattern-matching past floods, which matters because the events that kill people
are by definition the ones without precedent in the record.

The system is already running on real terrain. On the Mandakini valley, using a real
digital elevation model, Tarang delineates catchments up to 3,908 square kilometres and
produces for a severe storm:

| Settlement | Catchment | Peak discharge | Lead time | Alert |
|---|---|---|---|---|
| Kedarnath | 47.1 km2 | 1,100 m3/s | 65 min | RED |
| Gaurikund | 91.2 km2 | 1,444 m3/s | 100 min | RED |
| Rudraprayag | 3,908 km2 | 812 m3/s | 480 min | RED |

Sixty five minutes is not a lot. It is also the difference between a village that
moved uphill and a village that did not.

---

## 2. Technical approach

The pipeline is five stages, each a published hydrological method rather than a
heuristic.

**Stage 1: Terrain conditioning.** A raw elevation model is full of small pits that
are artefacts of the sensor, not real features. Water routed over it gets trapped and
never reaches the village. We fill these with priority-flood depression filling, adding
a tiny gradient (epsilon) rather than flattening, so that filled basins still drain
instead of becoming lakes. This single detail took our largest delineated catchment
from 63 square kilometres to 3,908.

**Stage 2: Flow routing.** D8 flow direction sends the water from each cell to its
steepest downhill neighbour. Accumulating those directions gives, for every point on
the map, the total upstream area draining through it. Reversing the operation from a
settlement gives that settlement's catchment: the exact patch of mountain whose rain
becomes its flood.

**Stage 3: Rainfall to runoff.** Not all rain becomes flood. The SCS Curve Number
method converts rainfall depth to runoff depth using land cover and soil, adjusted for
antecedent moisture, because a slope already saturated by three days of monsoon behaves
nothing like a dry one. This is where most naive models fail: they treat 100 mm of rain
as 100 mm of flood.

**Stage 4: Runoff to hydrograph.** Kirpich's formula gives the time of concentration
from catchment length and slope. A triangular unit hydrograph converts the runoff volume
into a discharge curve over time. The output is not a number, it is a shape: rise,
peak, recession.

**Stage 5: Channel routing.** Here is the failure we found and fixed, and it is the
part worth defending in front of a panel. Our first version modelled each village
independently. For Rudraprayag it returned GREEN, zero risk, while 1,065 cubic metres
per second was physically travelling down the valley toward it. The catchment mean
rainfall was 7.9 mm, below the 14.2 mm initial abstraction threshold, so the lumped
model concluded nothing would happen. It was wrong because a downstream town does not
flood from its own rain. It floods from everyone else's. We rebuilt it as a routed
network with lag-and-route channel translation between nodes. Rudraprayag now reads
812 cubic metres per second at plus eight hours.

**Landslide co-hazard.** Flash floods and slope failures share a trigger. An
infinite-slope factor of safety over the same terrain, driven by the same rainfall,
gives the percentage of unstable slope per catchment. Kedarnath's is 54.8 percent.

---

## 3. Feasibility and viability

**What is already built and verified.** Stages 1 through 5 run end to end on real
elevation data with real settlement coordinates. The network routing fix is verified
against the failure it was written to correct.

**Data availability.** Elevation from open global DEMs. Rainfall from IMD gridded
products and NASA GPM IMERG satellite estimates, both freely available with public
APIs. No proprietary data and no licence cost.

**The honest hard parts.**

*Calibration.* Curve numbers and routing coefficients are literature defaults, not
values fitted to Himalayan catchments. Mitigation: hindcast the June 2013 Kedarnath
disaster and tune against a known outcome. This is our next build item and is the
strongest possible validation, because getting 2013 right is a claim no reviewer
can dismiss.

*The last mile.* A discharge figure that never reaches a villager is a research
paper. Mitigation: integrate with NDMA's existing SACHET platform rather than
building a parallel alerting channel. SACHET already has the cell broadcast reach;
duplicating it would be both wasteful and slower to adopt.

*Ungauged validation.* Most Himalayan catchments have no stream gauge, so there is
no ground truth to check against. Mitigation: a low-cost sensor tier, ultrasonic
stage sensors on LoRa, sourced entirely from Indian suppliers. A costed bill of
materials from a single domestic vendor already exists. These do not drive the
forecast; they check it.

---

## 4. Impact and benefits

The 2013 Kedarnath disaster killed roughly 5,700 people. The rain was measured. The
gap was the hours between measurement and the people standing in the valley.

Tarang targets that gap specifically. It does not attempt to predict cloudbursts,
which remains genuinely hard. It attempts something narrower and more tractable:
given rain that has already been observed, tell the settlement downstream how much
water is coming and when.

Secondary benefits: the same engine identifies unstable slopes, so it serves
landslide warning from the same computation; catchment delineation supports
infrastructure siting decisions; and because the model is physical rather than
trained on history, it works on catchments with no flood record at all, which is
most of them.

---

## 5. Research and references

- O'Callaghan and Mark (1984), D8 flow direction over digital elevation models
- Barnes, Lehman and Mulla (2014), priority-flood depression filling
- USDA NRCS TR-55, the SCS Curve Number runoff method
- Kirpich (1940), time of concentration for small watersheds
- NDMA guidelines on flash flood and landslide risk management
- NDMA SACHET, the national common alerting protocol platform
- Central Water Commission flood forecasting network
- NASA GPM IMERG and IMD gridded rainfall products
- Geological Survey of India national landslide susceptibility mapping
- Post-event assessments of the June 2013 Uttarakhand disaster

---

## Open items before submission

- Confirm the internal round deadline and the exact required fields
- Confirm whether the SIH single-slide PPT template is required for the internal round
- Verify each reference above against the citation format the form asks for
