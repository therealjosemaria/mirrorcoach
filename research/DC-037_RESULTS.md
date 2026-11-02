# DC-037 — offline evidence-to-action behavior and readiness closure

There is now working opt-in offline selected-drill timing guidance in the EXISTING
batch runner. It combines explicit intent, usable current phase evidence, estimator
agreement, two-cycle persistence and cue arbitration. It does not infer anatomical
corrections from a typical-motion distance. Reliable learned biomechanical coaching
is still NOT established. This closes the current model-readiness assessment rather
than starting another distance-only data cycle.

## Behavior implemented

`mirrorcoach/drill_decision.py` supports only explicitly selected continuous
bodyweight squat timing drills. Selection includes target phase bands, context and
provenance. With no selected drill it says nothing. Loading/activity/range mismatch,
intentional pulses, unknown visibility/context, incomplete/stale/future/gapped
cycles or duplicate identities cannot confirm an action. Unsupported pulse drills
are not translated into full-standing/depth instructions.

For a selected phase, causal and refined duration estimates form an envelope with
two source-frame allowance. An action requires the entire envelope to lie beyond
the selected target band. This is a conservative algorithm-agreement policy, NOT a
calibrated error bound or independently validated confidence estimate. Duration
estimates can share bias. All original evidence clocks and estimated values remain
in output; no body-range normalization or normality threshold is involved.

Two distinct supporting cycles are required. Missing/ambiguous/opposite evidence
breaks the streak. Existing CoachingSession supplies8second per-action reminder
spacing and estimated speech occupancy, selecting at most one short action. The
only actions adjust selected lowering/rising/pause timing. No foot pressure,
joint load, spine or movement-quality diagnosis is synthesized from similarity.
Examples are brief because the policy has supported an action, not because adding
another phrasing template improved model accuracy.

## Actual cached-footage run

Twenty-five previously inspected development cycles from four recordings
(Marine4,w16ten,w02five,w19six) were evaluated in three predeclared scenarios.
The DC035 reference bank supplies source/feature/phase provenance; both original
causal and refined phase durations come from their immutable replay traces.
w12 was NOT an input, rerun, fitted or used for tuning. DC036 frozen code/model
hashes were checked unchanged after this work.

| Declared intent scenario | Eligible input cycle events | Generated cue events |
| --- | ---: | ---: |
| No selected drill | 25 | 0 |
| Research selected lowering1.75–2.25s | 25 | 6 |
| Research selected bottom pause0.75–1.25s | 25 | 6 |

These are counterfactual BENCHMARK INTENTS, not Jose's chosen session prescription
or universal correct tempo. All25cycle observations differ from each research
band under both duration estimates, but persistence/reminder/speech policy reduces
that to six cue events. Each scenario has one event for Marine,w02,w19 and three
for w16. For w16, cue clocks are5.5,13.9375,22.6875seconds, satisfying>=8second
reminders. The lowering event text is “For this drill, lower more slowly.” The pause
text is “For this drill, pause longer at the bottom.” They are alternative scenarios,
not instructions to combine targets silently.

The output key `spoken_action_events` is a legacy-style label for generated cue
text/events in this offline result. No speech synthesis, actual audio playback,
phone/glasses test or live delay measurement occurred. There is no independent
necessity/correctness denominator, so action accuracy remains null. Timing intent
behavior is demonstrated on real pose traces; synthetic cases only establish guard
mechanics and cannot certify physical coaching usefulness.

## Integration and verification

`scripts/evaluate_coaching_batch.py` has a new opt-in `--decision-evidence` mode,
optionally `--selected-drill`. Existing visual-review mode/defaults and legacy cue
logic are preserved; the new path does not call rejected anatomical visual cues.
Each recording gets its own decision/session state. Outputs refuse overwrite.

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m scripts.evaluate_coaching_batch --decision-evidence benchmarks/offline-results/DC-037/development-evidence.json --selected-drill benchmarks/offline-results/DC-037/lowering-drill.json --output <new-output-file>
```

Omit `--selected-drill` to reproduce the no-intent abstention scenario; substitute
`pause-drill.json` for the selected pause scenario. All evidence and intent files
are explicitly development/research-labelled. No production runtime or selected
user session was changed.

Full suite243passed in3.18s, including legacy batch/session tests; existing unknown
pytest-option warning remains. New synthetic tests cover unknown intent, extreme
novelty/unsupported anatomical proposals, context/pulses/weights, low visibility,
feature gaps, stale/future/incomplete evidence, timing disagreement, duplicate
cycles, target immutability, separate recordings, cooldown and prefix stability.
The actual25-cycle runs pass39deterministic replay/prefix comparisons, and all
per-source cue intervals meet the configured reminder rule. Policy hashes and
DC036 frozen hashes remain unchanged after evaluation.

Artifacts under `benchmarks/offline-results/DC-037/`: `development-evidence.json`,
`policy-lock.json`, selected drill configurations, three `*-results.json` files,
`behavior-verification.json`, `closure-receipt.json`. No new extraction, optimizer,
dataset/model download, installation, cloud spend, upload, code push, security or
live-pipeline changes. All old dirty work, frozen banks and validation receipts
are preserved.

## Readiness: what exists versus what is missing

Available now: provenance-bearing positive/provisional typical-motion retrieval;
one frozen MM-Fit held-out-participant comparison (DC036); and an offline rule
layer that conditionally translates persistent phase timing evidence into a short
selected-drill action or abstention. They are runnable components, not a trained
end-to-end general squat coach. Selected drill intent is explicitly supplied,
not inferred from narration or movement popularity.

Not established: reliable anatomical form assessment/action selection; independent
phase-timing error bounds; body/contact/spine/load observability; appropriate cue
necessity/usefulness; population coverage/calibration; validated complete/partial
rep and set tracking; live causal current-frame-to-audio behavior. Four monocular
estimated knee/hip angles and a similarity residual cannot identify a physical
cause or prescribe the right anatomical change. Synthetic tests and fewer repeated
cues cannot fix that representation limitation.

The remaining gates are concrete:

- MODEL/EVIDENCE: a component representation that actually observes the desired
  form property and qualifies its phase/current-frame support, plus calibration of
  timing evidence. No optimizer run on these few clips can establish that by itself.
- POSITIVE DATA/VALIDATION: broader permitted, context/view-diverse positive
  demonstrations and independent checks of whether proposed actions match the
  selected goal. No mistake catalogue or manual timestamp work from Jose is a
  prerequisite to positive learning. High-level review of a few generated coaching
  examples is a usefulness check, not a demand to annotate a bad-form dataset.
- RIGHTS: Nunzi footage remains private instructional/provisional analysis with
  unresolved training-use rights, so no fine-tuning on it. Existing licensed MM-Fit
  material supports the exploration already performed; rights are not a universal
  blocker to development.
- COMPUTE: no new GPU/software/cost decision is needed for this offline timing
  layer. No new model architecture or expensive training route has been selected
  or secretly started.

Smallest user-facing decision before an actual coached trial: select the intended
exercise/drill and its timing goal (or explicitly no tempo target). The two saved
benchmark bands must not silently become that prescription. If the required trial
is GENERAL ANATOMICAL FORM COACHING instead, the honest answer is not ready; the
next work must improve observable form evidence and validate action usefulness,
not collect another distance table or claim this rule layer learned best practice.

Keep explicit-intent/evidence/action separation, persistent observations and
abstention. Stop treating normality distance, demonstration frequency, test counts
or attractive phrasing as proof of correct coaching. Current assessment is closed
with these limits; no further data hunt or live setup was performed.
