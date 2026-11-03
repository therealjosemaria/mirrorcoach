# DC-040 — standard bodyweight behavior replay; movement-guidance gap confirmed

Standard bodyweight mode is implemented and runnable offline. It compares positive component trajectories, requires current complete evidence, records persistent differences, excludes weighted/pulse/intentional-pause/sumo/unknown contexts, and issues at most one supported cue with two-cycle confirmation and an8second reminder interval. No depth, stance width or pace target is silently prescribed.

The actual result DOES NOT establish useful body-movement coaching:32development events produced1framing setup cue,31abstentions and0movement/anatomical corrections. The movement-guidance goal remains unmet. Framing assistance and test counts must not be presented as its success.

## What ran

Frozen DC039component model retained25positive/provisional development cycles (14previously accepted,11provisional). Its source-excluded positive residual extents were learned separately per component from the existing25development results. An observed maximum is a descriptive development boundary, not a correct/safe range or a Gaussian probability. Known-reference coverage is a training sanity check, not generalization accuracy.

Replay:25reference-development cycles across Marine,w16,w02,w19 plus7previously inspected w01cycles as a clipped-framing DEVELOPMENT CONTROL. w01was never fitted into the bank or residual spans. w12/w18were not used. Source context is supplied from dataset/source review, not validated automatic live exercise recognition.

| Actual outcome | Count |
| --- | ---: |
| Reference-development events |25|
| Framing-control events |7|
| Cues on reference-development examples |0|
| Confirmed framing setup cue events |1|
| Movement/anatomical correction events |0|
| Events with persistent unmapped component difference |6|
| Events emitting no cue |31|

The one cue occurs at w01source-clip3.6875seconds: **Get both feet fully in view.** It follows two distinct cycle observations. The confirmation used current source-frame pairs33/35 and57/59, each at most0.125seconds before its event and visibly clipping the shoe regions. Their source identities and estimated boundary-point visibility were retained. Only those two observations were visually confirmed; later clip summaries were NOT used as evidence of current framing. No foot-pressure/heel-load diagnosis was made. No actual audio was played, no user response or correction effect measured, and this offline assisted-vision evidence is not a live pixel-clipping detector.

## Why persistent differences did not trigger a movement command

Six w01events persistently exceed the positive development extent for **stance_and_knee_spans**. At3.6875s, estimated residual0.12936leg-length units exceeds observed development max0.09504; nearest example is w02cycle0. Signed average differences are ankle span-0.09570 and knee span+0.12302estimated leg-length units. At5.375s the residual is0.13467 and the policy abstains.

These values do not establish that the person should widen/narrow the feet or change the knees. Body proportions, pose estimates and view can contribute; standard bodyweight mode does not prescribe one stance width. The control also lacks complete foot evidence. Persistence cannot turn an ambiguous residual into an anatomical cause. The policy explicitly records `persistent_reference_difference_without_justified_action`; it does not pretend that a movement was corrected.

## Instruction eligibility and the smallest missing target

Existing Nunzi proposals include wide/sumo setups, weighted pulses, holds and partial returns, with unresolved training-use rights. None was transferred as a required standard-bodyweight correction. Public-domain instruction records were also inspected by activity context:737860descent36.08–39.48is a BARBELL demonstration and only a language pattern; BOSTband-walk, step-down and heel-elevated goblet passages remain separate.

Already-local matching positive teaching DOES exist in864563: bodyweight descent212.96–225.06s; knee/toe-direction teaching229.8–245s; bodyweight support246.66–258.76s; repeated bodyweight demonstration259.22–265.14s. These records are instructional proposals, not automatic correct-motion or necessary-action labels. The knee/toe cue was already explicitly withheld pending a valid direction assessment; the support cue cannot establish pressure from video.

**The concrete next technical gate:** pair a positively demonstrated standard-bodyweight target with its actual observable direction/coordination measure. For this replay, a knee-to-foot DIRECTION relation with fully visible feet and declared view is more relevant than a stance-width RMS. Current span features and clipped toes cannot supply that relation. Select the positive demonstration portion of the already-local bodyweight instruction, preserve valid stance/body variation, and qualify signed direction/phase evidence and uncertainty before mapping it to a short action. An anatomical cue needs independent usefulness checking on supported observations; no mistake catalogue or manual timestamps from Jose are required for positive learning.

No further mode/tempo question is needed: standard bodyweight is already selected. No GPU, new install or data-rights acceptance is currently the blocking decision for this targeted local analysis. The block is observable target/action grounding and validation, not lack of prettier wording or more generic distance tables. This cycle stops here; no further automatic comparison/data-hunting cycle was launched.

## Runnable bundle and verification

New files: `mirrorcoach/bodyweight_mode.py`, `scripts/bodyweight_coach_replay.py`, `tests/test_bodyweight_mode.py`. The bundle `runs/DC-040/bodyweight-pilot/standard-bodyweight-bundle.json` includes the frozen component model and learned descriptive support policy. `development-events.json`, `bodyweight-results.json`, `summary.json` and `policy-lock.json` retain full evidence/context/decision traces.

From the isolated Pi workspace, rebuild into a NEW output directory:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.bodyweight_coach_replay --root . --output-dir runs/DC-040/new-build
```

Run the SAVED bundle without fitting:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.bodyweight_coach_replay --root . --bundle runs/DC-040/bodyweight-pilot/standard-bodyweight-bundle.json --events runs/DC-040/bodyweight-pilot/development-events.json --output-dir runs/DC-040/new-replay
```

79relevant portable tests pass in0.48s (15new plus64existing). They cover negative contexts, estimator/input confidence, unknown/future/stale/source-mismatched evidence, duplicate cycles, persistence, at-most-one cue, cooldown and prefix stability. These synthetic mechanics controls do not establish actual movement-correction accuracy. Existing unknown pytest-option warning persists.

Actual replay and saved in-memory bundle match for32/32events; separate standalone saved-bundle CLI also reproduces32/32events exactly.16replay/prefix checks pass, as do actual reminder constraints and artifact hash checks. Fixed replay/build/verifications take3.414s excluding historical pose inference. A192frame control cache was transformed with existing NumPy, with no new pose inference, model training or reference admission. All outputs remain in the Pi workspace runs directory.

Archive and frozen DC039/w12artifacts remain unchanged; old Pi project/services and Mac source/final videos are preserved. No new installs, downloads, paid compute, uploads to training services, production defaults, glasses integration, pushes or further deletions. Tailscale reauthentication was completed through the normal user-approved flow, without settings changes or bypass.
