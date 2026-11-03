# DC-039 — runnable positive component trajectory memory

The Pi now has a saved exploratory component-reference model, not just feature arrays. It retains25phase-aligned positive/provisional cycles from4development recordings (14accepted,11provisional). Each comparison excludes the whole query recording/source/video identity, preserves native units, phase residuals, real timing and source-quality roles, and returns no anatomical corrective verdict. No optimizer/network training occurred.

## Implementation

`mirrorcoach/component_reference.py` aligns the same11completed-cycle phase anchors as DC035. Admission requires every used/interpolation-bracketing component frame to be supported, finite visibility>=0.6, gaps<=0.25s and fresh past-only generated endpoints; anchor clocks must agree with real phase durations. Missing components are not filled or averaged into supported ones. Existing positive/provisional rights and quality admission guards are reused. Actual examples are retained rather than one Gaussian or an average pose.

The test suite found a real alias-exclusion defect: matching the query video hash could exclude the original while leaving its differently hashed derivative. Exclusion now propagates to the entire known canonical recording group. Alias references count once per canonical recording, and the same video hash cannot be split across bank groups.

Each component uses its own phase-aligned RMS in native units and reports per-recording nearest examples, phase residuals and estimated visibility. Different units/dimensions are never aggregated into a global quality score. Camera-axis joint offsets require a shared registered frame; none exists for the development sources, so they are retained as observables but withheld from comparisons. Pairwise-angle mathematical rotation invariance does not establish monocular pose/view accuracy.

## Fixed development results

Only Marine,w16,w02,w19 were used. No w12/w18 input, new pose inference, media/model download, installation, live integration or threshold tuning.

| Component | Compared queries /25 | Median residual | Withheld cases |
| --- | ---: | ---: | --- |
| Torso/pelvis axes |25|2.916 estimated degrees|0|
| Torso/thigh coordination |25|8.398 estimated degrees|0|
| Camera-axis normalized joint offsets |0|unavailable|25unregistered-frame|
| Stance/knee spans |25|0.05496 estimated leg-length units|0|
| Shank/foot directions |15|6.532 estimated degrees|10unsupported-foot|
| Elbows |19|17.799 estimated degrees|6unsupported-arm|

All ten w16foot trajectories are withheld; all four Marine elbow trajectories and two w19elbow trajectories are withheld. This preserves useful torso/leg comparisons while explicitly abstaining locally. It does not identify a fault or a correct replacement movement.

Nearest recording differs from the legacy lower-body choice in14/25torso-axis,8/25coordination,20/25span,15/15foot and12/19elbow comparisons. These are descriptive component differences, NOT accuracy improvements. The original DC035bilateral lower-body output reproduces EXACTLY for25/25queries:0changed; median10.54765, range8.17549–17.92538estimated degrees. Different component residuals cannot be called better merely because their numbers are smaller. The measured gain is additional supported component trajectories and explicit local abstention; no improved anatomical correctness has been measured.

## Runnable artifact and checks

Model: `runs/DC-039/component-pilot/component-reference-model.json`, SHA256
`e25baf4738706d14cd04d7cafdb709284cb2e25ffc111bcb0a1f029e004d1897`.
Queries and full results: `development-queries.json`, `development-comparisons.json`, `summary.json`, plus frozen `policy-lock.json` beside the model.

Build from checked development caches (use a NEW output directory):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.component_reference_pilot --root . --output-dir runs/DC-039/new-build
```

Run the SAVED model without rebuilding/fitting:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.component_reference_pilot --root . --model runs/DC-039/component-pilot/component-reference-model.json --queries runs/DC-039/component-pilot/development-queries.json --output-dir runs/DC-039/new-comparison
```

The standalone saved-model command reproduced all25query outputs exactly. In-process save/load25comparisons also match; model/artifact hashes verified. Real-data metadata probes verify pulse-context abstention, low-component-confidence abstention and renamed-video whole-recording exclusion. Output writes are restricted to this migrated workspace runs directory.

64relevant portable tests pass in0.39s, including9articulated geometry/output tests,8component alignment/memory tests and47existing reference/decision tests. Synthetic controls check units, confidence, recording aliases, context/frame matching, missing data, phase gaps/freshness/clocks, multimodal retention, amplitude/timing preservation, normalization invariances and serialization. Tests are mechanics evidence, not human coaching labels. Existing unknown pytest-option warning persists.

The complete fixed build/replay/serialization run took1.392s on PiPython3.13.5/NumPy2.2.4, excluding historical pose inference and DC038feature extraction. Saved model/results/reloaded CLI artifacts total about2.92MB. Source archives and frozen DC032–038/w12artifacts were not modified. Old Pi project remains separate and clean. User-approved Mac private-cache removal was independently verified and recorded earlier; no further deletion occurred.

## Readiness and exact remaining barrier

Available: a runnable source-excluded, phase-aware, component-masked positive/provisional reference bank with reproducible inference. It can say which supported geometric component resembles which stored demonstration and where residuals occur in a completed cycle. It cannot infer that an uncommon movement is wrong or what anatomical action is needed.

Remaining barriers: monocular pose/segment errors and unregistered camera frames; tiny context/view coverage and provisional reference quality; no fresh evaluation of THIS richer representation; and no independently validated mapping from a component residual to a useful appropriate action for the selected exercise goal. A scalar residual does not establish cause, safety, contact pressure, joint load or spinal form. Confidence masks are support checks, not calibrated anatomical accuracy. No mistake catalogue or user manual timestamps are prerequisite to continued positive learning.

Keep the component bank, explicit source quality and local missing-evidence abstention. Stop short of integrating it into anatomical speech. The next evidence gate is frozen evaluation of the richer representation on a genuinely reserved participant/view and high-level review of a few evidence-grounded proposed actions, not another wording template or a threshold widened to pass known clips. No new GPU purchase/install is required for the current executable model, and none was started. This cycle is complete with a working artifact and honest limits.
