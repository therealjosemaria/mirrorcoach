# Washington transfer: failed early; rules unchanged

Source: **Washington Park Chiropractic — How to Perform a Squat / Part 3: The Air
Squat — side view, 37.245–44.461 source seconds**, MdUaeVJGyR0. Existing extracted
frames only; official training-pool/historical prepared-only roles retained, now
exposed development transfer. Not a fresh test or training example.

## Actual results

| Frozen case | Actual output | Outcome |
| --- | --- | --- |
| W3 upright still,37.245125s | upright_visible;motion_not_established;no cue | Pass |
| W1 descent comparison,37.245125→39.665125s | phase unresolved;relationship unresolved;no cue | Fail:required affirmative teaching action missed |
| W2 ascent comparison,42.042125→44.461125s | No prediction | UNRUN after failed W1 early gate |

Planned3new cases:1pass,1fail,1unrun. Two new pose calls of four allowed; no image
retry, alternate leg, crop, threshold adjustment, training, model swap, acquisition
or extra source. Original Healthfx4/4 predictions reproduced exactly from saved
raw landmarks; those are protected-case checks, not new Washington successes.

## What blocked the cue

W1 model-derived changes under the same native-pixel rules:

- Hip back relative to ankle: **14.5688pixels**, exceeds3-pixel requirement.
- Knee bend: **31.0802degrees**, exceeds10-degree requirement.
- Hip down: **1.6497pixels**, below the unchanged **3-pixel** phase requirement.

All selected points passed the visibility/in-frame/segment gates. Upright and
query overlays plausibly follow the same foreground model-left chain. Visually,
the second endpoint has more knee bend and hips farther back, but the estimated
hip point has little vertical change. The additional hip-down condition prevents
descent classification, so the instruction library is never selected. The actual
output remained no cue; no altered-rule prediction or counterfactual score ran.

This isolates the immediate decision-rule blocker. It does not establish whether
the condition is unnecessary or hip placement/phase evidence is insufficient.
Frames are2.42seconds apart: endpoint change is not independent verification of
continuous descent, absence of intervening phases or exact within-repetition
timing. The expected endpoint label stays frozen and W1 stays failed; do not
retroactively relabel it to rescue the score. No form fault or safety judgement
follows from the missed cue. No general phase/model-accuracy rate is established.

## Execution, repair and checks

The existing coaching module, cue, selected23/25/27/29/31chain, image-left view,
MediaPipe0.10.21Full/detector hashes, static pose configuration and every numeric
rule stayed unchanged. Native640×360 source images were not resized/cropped for
inference. Absolute3-pixel thresholds were not scale-normalized for this source;
do not generalize their reliability across distances/resolutions.

A new wrapper handles the native dimensions and staged transfer. Initial
zero-image preflight failed because a descriptive view tag(image_left_source_fixed)
was passed to the existing API expecting image_left. Fixed only that mapping;
preserved initial wrapper, lock, attempt and exact error in WRAPPER_REPAIR.json.
No Pose constructor or image call had run at that failure. This is an explicit
zero-image integration repair, not an inference retry or model/criteria change.
Direct saved-case check then reproduced all4old outputs exactly. Constructor-only
preflight passed with zero process calls. W3overlay was reviewed before W1; W1
failure stopped the run before W2. Runtime projection/feedback notices retained
as limitations, not reinterpreted as a calibrated accuracy guarantee.

431engineering tests and4subtests passed after the wrapper fix; two optional
skips and the existing pytest configuration warning. Actual preflight/W3/W1
execution checks the wrapper; engineering passes do not make W1coaching pass.
Two complete raw pose records and overlays remain ignored on the Mac; selected
points, measurements, hashes and recovery paths are in POSE_EVIDENCE.json. No new
Pi backup, source-media upload or weight change is claimed.

Evaluation/review record was made494.27seconds after the declared start; final
verification/publication follow separately within the original30-minute cap.
Zero paid compute, training updates, student/teacher generations or downloads.

## Parent and methodology decision

**Transfer FAIL; parent OPEN.** Keep the working Healthfx instruction and stance
component; no production default changes. This is bounded diagnostic learning,
not improved Washington coaching. The specific new evidence is that two required
movement signals are available but the extra phase guard blocks the action.

Keep exact prior-case preservation, frozen rules and the early stop: they exposed
the missing behavior without using the remaining2calls or hiding it behind an
aggregate score. Improve future wrapper checks by validating saved-case API inputs
before importing/initializing the model; this repair was avoidable integration work.
Task admission must distinguish endpoint change from continuously verified phase.
Do not infer exponential or every-cycle improvement from this failed result.

Next proposed decision: review the hip-down phase requirement against already
saved landmarks and source context, separating rule necessity from perception/
phase uncertainty before proposing one change. No automatic gate removal, numeric
retuning, additional inference, training or scope expansion. Training is not
justified by this test: the observed miss is at the phase-to-action gate, with
unresolved measurement/label limits, not demonstrated missing learned hip-back
recognition. Preserve the failed score and original task/source roles.

## User direction after testing: exercise-context teaching opportunities

Before publication, Jose clarified that this affirmative instruction is useful
before/during sets or while standing between sets of the same ongoing exercise.
Near-execution timing is preferred, not a hard correctness requirement. The set
count is configurable; three is an example. The original phase-gated task was
stricter than that intended product behavior.

Original W1failure, W3pass and W2unrun remain historical under their frozen
contract. Do not count a new-context pass without implementing and evaluating a
new version. The failure is not evidence that the underlying hip-back teaching
is unusable or must be trained. Future applicability should depend on a known
active squat exercise/bout, not exclusively on the instantaneous descent phase.
Standing alone neither proves nor disproves that ongoing context. Continue to
separate a general teaching instruction from a claim about an observed defect.
The raw phase/visibility measurements can still be evaluated independently.

This supersedes the next-decision proposal above: first version exercise-context
cue criteria from this clarification, using saved evidence, rather than tune the
3-pixel threshold solely to pass the old test. No more inference/training ran.
