# Athletic squat — sampled leg consistency passes; precise tempo unmeasured

**Clip: Athletic side-view squat — grey top and maroon trousers**, WTaypN04omQ.
One fixed existing section, four checked full-body samples, same pure-black
padding removal [136,0,248,192], unchanged MediaPipe0.10.21Full configuration.
Source remains training-pool, historically exposed development diagnostic;
this is not fresh validation or independent-person generalization.

**Sampled leg consistency and bend/unbend pattern: pass.** Fixed model-left
hip/knee/ankle23/25/27plausibly follow the larger foreground leg at all four
visually inspected positions. No side switching, phase-driven chain selection,
retry or substitute. Both middle angles are smaller than both endpoint angles,
matching the frozen upright-low-low-upright visual expectation.

| Native source time | Projected internal knee angle | Min visibility | Origin |
| --- | ---: | ---: | --- |
|23.100s|161.8degrees|0.948|Exact cached padding-probe A |
|23.767s|88.9degrees|0.952|New independent still detection |
|24.800s|72.3degrees|0.961|Exact cached padding-probe B |
|25.467s|170.4degrees|0.923|New independent still detection |

Exactly two new detections, two reused results, four sample positions; these are
not four new independent predictions or four videos. Cached image hashes,
decoded dimensions, model assets/configuration and result hashes were checked.
Whole person retained; removed columns verified dark by the same tested helper.
One constructor-only preflight passed in0.215s with zero process calls. Existing
staged runner reused unchanged. Raw new A/B records and cache pointers/hashes
are retained. Observation origin marks actual new detections separately from the
pre-inference plan's planned entries. Annotated plots are ignored local artifacts.

**Timing: coarse observations only, no accurate tempo verdict.** Four source
timestamps span2.366667s, with sampling gaps0.666667/1.033333/0.666667s. They
show a change toward more bend early and a return toward upright late. They do
not establish exact descent start, bottom time/dwell, ascent start, standing
arrival or complete repetition duration. Do not call the2.367s observation span
the measured repetition time, assign the largest observed bend the exact bottom
event, interpolate sparse points as ground truth, or assume the middle two low
samples prove a continuous hold. No fast/slow or acceptable-tempo coaching verdict.
Phase durations remain null. Between-sample identity/trajectory is unobserved:
sampled consistency is not continuous tracking, even though the model side stays
fixed. Anatomical left/3D angles and form correctness are not independently verified.

Budget: four positions/two new detections/30minutes; scientific outcome recorded
about155s after card freeze with2minutes reserved for initial preparation.
Zero training, optimizer/checkpoint changes, new models/dependencies/downloads,
paid compute, VLM/teacher calls or live-device work. Existing source split and
historical results unchanged. No automatic extra frames or inference follows.

New pure-Python summary checks the fixed four-row pattern and rejects missing/
low-visibility/nonchronological measurements. Two new tests verify expected and
reversed ordering and ensure phase durations stay unmeasured. Main suite394tests
plus four subtests pass, two optional Pillow checks skipped there, existing pytest
configuration warning. Those crop tests passed separately in the prior cycle;
they were not rerun here. Unit tests are engineering evidence, not pose accuracy.

Review: reusing hash-verified independent still outputs answered the sequence
extension with only two new calls. Deterministic full-person preprocessing and a
fixed visible leg remained useful across these four samples. We now have a local
sampled bend-and-return observation, beyond the previous two-image comparison.
The limiting resource for timing is temporal sampling, not a demonstrated need
for training. The NORM_RECT warning and small raster still limit angular precision.

Keep the crop/fixed chain and precise provenance. Next proposed increment: have
the Pi prepare a denser, timestamp-preserving packet from this same short existing
section, then freeze a modest frame budget and phase-boundary uncertainty criterion
before inference. This should target actual timing evidence, not another sparse
still-pair test. No manual user timestamps, new video acquisition, training or
coaching expansion is justified yet. Dense preparation/inference has not run.
