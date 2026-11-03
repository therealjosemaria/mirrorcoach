# DC-041 results — directional coordination remains uncertified

## Capability outcome

Implemented and exercised a new directional-geometry/uncertainty module and fixed cached replay. **No justified movement correction is available from this proxy.** DC040's framing assistance is retained; it is not movement-coach success. Positive-reference learning continues to be the governing method, with no mistake catalogue prerequisite.

The intended target is foot-relative knee travel projected onto an independently established support plane, compared with heel-toe direction. Camera vertical is not floor normal. This differs from the additionally measured unsigned angle of the foot outside the hip-knee-ankle bend plane. That proxy is neither patella orientation nor an inward/outward knee diagnosis. A shoulder/hip line is not spinal curvature.

## Fixed development evidence

Five existing recordings, 1,184 cached frames, 32 previously inspected cycles and 352 phase-anchor records. Source video and cache hashes checked; actual source pixel dimensions used. No new inference, fitting, footage download or evaluation tuning.

| Source | Frames | Left/right supported frames | Fully supported bilateral cycles |
| --- | ---: | ---: | ---: |
| Marine bodyweight, 512x288 |224|224 /224|4 /4|
| MMFit w16, 400x540 |384|35 /377|0 /10|
| MMFit w02, 960x540 |192|192 /192|5 /5|
| MMFit w19, 960x540 |192|192 /192|6 /6|
| MMFit w01 framing control, 960x540 |192|1 /49|0 /7|

Support means finite, visibility >=0.6 and all required points inside the source image, not certified geometric accuracy. **15/32** cycles retain both legs/feet throughout. Phase anchors use actual nearby cached frames and record time offsets; they do not fabricate interpolated poses. Every cycle's evidence ends before its existing event clock. w01 remains development-only and never enters a reference fit.

The visible estimated bend-plane/foot proxy has wide source/side-dependent values. At a purely hypothetical **5 mm Euclidean upper error per point**, median angular uncertainty bounds range approximately **8.0–11.0 degrees** across source/sides. These are sensitivity calculations, not calibrated confidence intervals or thresholds. Hip-knee and knee-ankle length variation implies necessary coordinate-error lower bounds spanning **0.00716–0.03330 estimated world units** across cycle/segments, assuming fixed rigid lengths and stable metric scale. Thus the 0.005-unit upper-bound assumption is inconsistent with these estimates under that assumption. The lower bound cannot be inverted into an upper accuracy guarantee; scale drift/pose error can cause these changes.

The audit found no independently calibrated support-plane/temporal coordinate frame or justified coordinate-error upper bound in the cached contracts. It therefore leaves all 32 target directional actions absent. Raw proxy angles are diagnostics, not prescriptions to move knees, widen stance, change depth or alter tempo.

## Geometry and verification

A synthetic exact counterexample gives identical projected landmarks and identical thigh/shank lengths but bend-plane/foot proxy values **58.0601 versus 1.8574 degrees**. This demonstrates non-identifiability from projected points plus bone lengths alone. It does not prove full RGB priors can never infer useful depth, or measure actual human estimation accuracy.

New tests cover exact geometry, proper rigid transforms/scale, conditional perturbation bounds, signed support-plane direction, zero travel, straight-leg/short-foot degeneracy, missing calibration, occlusion isolation, pixel aspect ratio and the counterexample. 17 new tests plus 75 existing selected portable tests: **92 passed**, existing unknown pytest option warning only. Synthetic tests validate mechanics, not coaching appropriateness.

DC041 saved reports match byte-for-byte on an independent rerun. All **32/32 DC040** saved replay rows match the previous results exactly (1 framing cue,0 movement corrections). The DC040 bundle SHA remains bd7882fafc7b0ca6669d13fe0a08d4cea61bdc6626c3dabe3595c9d27fba2458. Frozen DC036 JSON hashes are recorded and unchanged; no w12 outcomes were loaded or tuned on. Archived inputs and runtime defaults were not written.

## Ranked trainer-like suggestions

Canonical AGENTS.md and PRODUCT_REQUIREMENTS.md now retain the user's next capability, and docs/CUE_CANDIDATE_CONTRACT.json records the interface. Separate:
1. observed difference / reference support;
2. measurement confidence and uncertainty;
3. exercise-specific coaching priority with explicit provenance.

Hard eligibility/context/phase/persistence/actionability gates precede ranking. Resolve conflicts and cooldowns, emit at most one actionable movement cue, reassess. No universal ordering of feet/knees/trunk/arms, probability of injury inferred from rarity, or assumption every positive pattern is one Gaussian. This interface does not implement or validate an injury/priority model.

Primary research checked:
- [Lorenzetti et al., stance and foot angle](https://pubmed.ncbi.nlm.nih.gov/30026952/): stance/foot-placement and task loading affect motion/joint moments; not a prospective injury-probability estimator.
- [Demers et al., stance and anthropometrics](https://pubmed.ncbi.nlm.nih.gov/29997725/): body proportions/stance change joint-angle patterns.
- [Fry et al., loaded knee restriction](https://pubmed.ncbi.nlm.nih.gov/14636100/): restricting forward knee travel redistributes knee/hip torques; not a universal knees-behind-toes rule.
- [Glave et al., bodyweight arm position](https://pubmed.ncbi.nlm.nih.gov/22158095/): arm position changes range of motion, so it is not universally irrelevant.
- [Haberkamp et al., single-leg pose validity](https://pubmed.ncbi.nlm.nih.gov/36198251/): task/plane-dependent agreement in a different pose pipeline/task; not an error bound for ours.

## Keep/change/stop and next gate

Keep the explicit target/proxy distinction, conditional uncertainty functions and abstention evidence. Stop using this uncalibrated bend-plane proxy as an anatomical action trigger; do not widen tolerances to force cues. No production or live changes.

The next smallest targeted feasibility input is a **small positive bodyweight-squat calibration/validation recording** with fully visible hip/knee/ankle/heel/toe, known support plane/camera and independent position/direction reference (for example synchronized calibrated second view/markers or an appropriately validated 3D measurement). Approximately3–5positive repetitions can test measurement feasibility, not establish generalization or injury reduction. No bad-form performance or manual timestamps is required. A validated, view-specific empirical error assessment could replace this audit's conservative worst-case certificate; this is not a claim that every monocular coaching system requires analytical error guarantees. Such validation is currently absent. After measurement is supported, check the existing positive instruction's action appropriateness and static-foot/task assumptions before ranking.

External acquisition is pending a concrete source/capture decision, not denied authorization. No new capture/download/install/upload/cost was requested or executed in this cycle. The current model is not ready to promise reliable directional form coaching.

## Deliverables and rerun

- mirrorcoach/directional_coordination.py
- tests/test_directional_coordination.py
- scripts/directional_coordination_audit.py
- runs/DC-041/phase-audit/{summary,cycle-evidence}.json
- runs/DC-041/dc040-regression/saved-policy-results.json
- docs/CUE_CANDIDATE_CONTRACT.json

From the isolated Pi workspace:
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.directional_coordination_audit --root . --output-dir runs/DC-041/new-audit
```

Retrospective: the targeted audit exposed an actual observability/accuracy gate rather than adding another distance threshold. Visibility alone was insufficient. Next effort should secure independent measurement evidence before further anatomical-cue rules; additional generic similarity sweeps will not resolve this gate.
