# Athletic side-view squat — runtime repaired, comparison inconclusive

Clip: **Athletic side-view squat — grey top and maroon trousers**,
source WTaypN04omQ, fixed existing full-body images23.100s(A)/24.800s(B).
The same frozen packet, expected greater bend inB, model and success criteria
from transfer-v1 were preserved. Source remains training-pool and historically
exposed development diagnostic; not fresh validation. Previous results unchanged.

**Runtime verification: passed.** One constructor-only preflight in the approved
unsandboxed terminal initialised and closed the unchanged MediaPipe0.10.21Full
runtime in0.214s. Pose.process was patched to raise/count any call: zero calls,
zero images loaded. Existing model/detector hashes matched before construction.
Logs reported OpenGL2.1/Metal on AppleM1Pro and the CPU XNNPACK delegate. No new
model, dependency, security setting or persistent service was introduced. This
execution-context change resolved the observed initialization block; it is not
a claim to have exhaustively isolated the underlying macOS graphics mechanism.

**Knee comparison: inconclusive, pass criteria not met.** Exactly two detections:

| Fixed image | Outcome | Locked chain | Minimum visibility | Projected internal angle |
| --- | --- | --- | ---: | ---: |
| A —23.100s | Pose found; overlay plausible on foreground leg | model-left23/25/27 |0.960|166.3degrees |
| B —24.800s | No pose returned | same chain selected before inference | unavailable | unavailable |

A overlay was inspected and the foreground chain locked in A-review-lock.json
before stageB. The second constructor worked and detector.process completed, but
returned no pose_landmarks. The runner stopped at its existing no-pose guard.
NoBlandmarks or angle exist, so relative-bend ordering and physical-leg consistency
across the pair remain unmeasured. This is a detector-coverage limitation on this
specific low-squat image, not an observed wrong-angle prediction. Model visibility
is not a calibrated probability of correct placement;Aangle is projected geometry,
not independent anatomy. Continuous tracking, form and coaching were not tested.
The runtime's NORM_RECT/IMAGE_DIMENSIONS warning remains a precision limitation.

One zero-image preflight plus two processed image detections; no inference retry,
substitution, crop, training, teacher/VLM call, download, paid compute or checkpoint
change. Initializer failure in v1 remains historical. outcome.json records about
103seconds from card freeze to scientific outcome, within the30-minute budget
with2minutes reserved for initial preparation. Publication follows separately.
Existing runner was reused unchanged.392tests plus four subtests passed in3.76s
with the existing pytest configuration warning; these are engineering checks.

Review: runtime access was verified before consuming detections, removing the
previous execution blocker cheaply. We then obtained useful localization forA
and a concrete absence of pose forB, rather than a fabricated comparison. Keep
that distinction and stop at the two-image cap. Original384x192frames contain
substantial black side padding and a small person. Framing may contribute to
coverage, but this run did not establish the cause of the missingBpose.

Next proposed increment: freeze one identical side-padding-removal rectangle for
both existing images, retain head-to-feet/context in both, and compare this one
input change against the saved original outcomes with at most two new detections.
Preflight constructor access first; do not change model or training. That proposal
has not run and needs its own authorization. No training is justified by this
coverage failure yet. Raw images/overlays/caches and weights remain outside Git.
A overlay can be rendered from saved landmarks without further model calls.
