# Dense Healthfx consolidation

**PASS: two distinct already admitted hip-lowering observations on the same
Healthfx S1 side-view bout**, with no new pose inference or threshold changes.

Inspection found retained `image_points` in
`benchmarks/private/four-component-measurement-v2/POSE_TRACE.json`; the dense
`MEASUREMENTS.json` was not the only surviving record. Recomputed from those raw
MediaPipe Pose Full landmarks using existing `LockedHipLeg` / hip geometry.
No coordinates or independent labels were reconstructed from prior cue outputs.

`DENSE_HEALTHFX_FREEZE.json` fixes the expectations before adapter scoring.
The old dense contract already admits S1 lowering from the source's 64.2 s setup
through its reviewed bottom interval, with the unchanged 10-degree knee-bend
precondition and positive hip-back rule. The chosen current frames at 64.8 and
65.0 s are early lowering after its descent-start bracket and before its
bottom-reached bracket. No new phase labels or post-result threshold fitting.

| Setup → current | Locked leg | Backward hip change | Knee bend | Adapter | Text |
| --- | --- | ---: | ---: | --- | --- |
| 64.2 → 64.8 s | model-left 23/25/27/29/31 | 11.89306640625 px | 27.08094631061462° | inside | Good, hips back. |
| 64.2 → 65.0 s | same locked leg | 14.640518188476562 px | 43.37960908716698° | inside | Good, hips back. |

Same woman, 384×192 image coordinates, near-side image-left view. Setup-selected
left leg is retained throughout. The measured differences agree with the old
dense values to 1e-9; those old files and policies are hash-preserved. These
windows do not duplicate the earlier sparse 64.6→65.666667 pair.

`DENSE_HEALTHFX_REPLAY.json` contains ready chronological observation rows with
`first`, `second`, `adapter_kwargs`, `result`, source times and leg identity. Use
its two rows at source times 64.8 and 65.0 s. Both use the same reference identity
`Healthfx-S1-prefix-64.2`, supporting stable two-observation integration without
substituting PureGym evidence into the Healthfx actor context.

Reproduce with:
`PYTHONPATH=. .venv/bin/python benchmarks/training-runs/2026-11-09/technique-response-v1/hips/dense_healthfx_replay.py`.
The script asserts the prior admission, unchanged view/size/leg, expected relation
and phrase, agreement with historical numeric geometry, preservation hashes, and
exact reproducibility across two runs. All checks passed.

The two current frames are genuinely different saved observations, but the windows
share a setup anchor and come from one repetition. They are correlated regression
evidence, not independent people, independent rep trials, new real correction
coverage or automatic phase recognition. No change to the root integration was
made by this worker. No training, fitting, source acquisition or Git staging.
