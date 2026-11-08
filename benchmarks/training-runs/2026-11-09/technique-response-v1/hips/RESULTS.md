# Hip response adapter: bounded result

**PASS for the frozen exposed regression and synthetic adapter checks.**
This is not new real corrective-accuracy evidence or a newly trained hip model.

New implementation: `mirrorcoach/hip_response.py`; unit/regression checks:
`tests/test_hip_response.py`. Existing hip/leg-lock modules remain unchanged.
The common dict contract supplies component, relation, value, bounds, distance,
reference/evidence identity, specific cue or null, reason and source IDs. It
adds explicit supplied phase and contextual admission. The parent session owns
chronological response interpretation, response delay, wording variants and queue.

The adapter reuses `hip_practice.assess` arithmetic. Default acceptance remains
strictly positive projected hip-back movement while the knee bends at least
10 degrees; this is the preserved directional observation rule, not a new fitted
range. It is not a static hip-location classifier. An observation from a hold,
ascent or unknown phase is unavailable, not a posture fault. Context and phase
are supplied, not automatically detected.

## Actual cached outcomes

`REPLAY.json` contains the exact numeric results and preservation hashes.
All six cases were exposed in earlier work; none is a new blind trial.

| Existing case | Expected | Result | Actual text |
| --- | --- | --- | --- |
| Healthfx 64.6→65.666667 s | Following | inside | Good, hips back. |
| Washington 37.245125→39.665125 s | Following | inside | Good, hips back. |
| PureGym locked right 3.6→4.0 s | Following | inside | Good, hips back. |
| PureGym locked right 3.6→4.2 s | Following | inside | Good, hips back. |
| PureGym locked right 3.6→4.4 s | Following | inside | Good, hips back. |
| PureGym locked right 3.6→4.6 s | Following | inside | Good, hips back. |

These preserve the previous following judgements with current accepted shorter
phrasing. The old reports and their original phrases/scores were not rewritten.
The PureGym anchor is a supplied comparable lowering observation, not a required
backward displacement target to retain through every future depth/rep/actor.

Eight separate synthetic replay cases cover initial forward/no-back evidence,
movement toward the boundary, unchanged evidence, match, recurrence, ascent,
explicit off-task context and an optional finite-upper departure. The unsupported
upper departure emits no direction. These are labelled artificial adapter inputs;
no walking/floor activity detection, real overcorrection response or visual
classification is claimed. Missing evidence does not establish those activities.

## Verification

- Frozen expectations saved before scoring in `FREEZE.json`.
- `PYTHONPATH=. .venv/bin/python benchmarks/training-runs/2026-11-09/technique-response-v1/hips/replay.py`:
  **6/6 real exposed positives, 8/8 synthetic cases**, protected cached inputs and
  old modules unchanged. The command replays saved measurements, never calls a
  pose model or reads new video frames.
- `.venv/bin/python -m pytest -q tests/test_hip_response.py tests/test_hip_practice.py tests/test_locked_hip_leg.py`:
  **47 passed**, existing pytest configuration warning retained.
- No new pose calls, training, fitting, source downloads or Gemini calls.
- No Git staging or commit by this worker.

## What improved and what did not

Improved: hips now expose a composable numeric relation and evidence identity,
preserve the good cached outputs, reject unadmitted context and distinguish
unsupported numeric departures from actionable sourced corrections. The source
audit directly checks whether the reverse direction exists instead of adding
phrases by symmetry.

Remaining gap: real not-following hip accuracy and trainee response are still
unmeasured. There is no learned upper hip-back boundary, source-supported reverse
direction or calibrated sign-boundary noise tolerance. Pixel distances cannot be
compared across different transforms, selected legs, anchors or people. Do not
loosen the default or fit an upper merely to fill a matrix cell. Broader-context
and real correction cases need separately sourced evidence, not another render.

Methodology kept narrow: reuse geometry, inspect one full source in context,
separate speech grounding from measurement targets, preserve historical failures,
and report unfilled coverage honestly. No discarded experiments or new video were
needed to establish this adapter result.
