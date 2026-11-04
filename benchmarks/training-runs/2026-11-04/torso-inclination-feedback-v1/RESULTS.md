# Selected torso-inclination feedback: partial baseline passes

The user approved testing the inclination approach and explicitly excluded spinal
rounding. This cycle implements one small source-grounded two-message policy,
reuses existing cached geometry,and runs the frozen cases without training.

## Actual outputs

| Case | Evidence type | Actual output | Result |
| --- | --- | --- | --- |
| Healthfx low squat,67.300s | One real exposed positive image | Good. Keep your chest lifted. | PASS |
| Reference inclination +12° | Synthetic angle-direction control | Lift your chest a little. | PASS |
| Reference inclination +20° | Synthetic angle-direction control | Lift your chest a little. | PASS |

Real affirmation1/1;synthetic direction2/2. Real required-adjustment accuracy is
**UNMEASURED**. These are not three real videos or a held-out correction benchmark.
No new image/model call,training,download or threshold retry. Actual JSON records
and SUMMARY.json preserve outputs. The private review image shows the real
67.300s frame with its measured line and actual sentence;REVIEW_ARTIFACT.json
records its path/hash. It is not tracked in Git.

## Frozen task and criterion

**Video: Healthfx — Body Squat,a physiotherapy perspective — side-view prisoner
squat**,source`t_QsjDtqHN4`. Selected pattern65.666667s;current67.300s. Same
person,hands-behind-head variation,fixed near-side camera and low-squat context.
Both native input views were inspected before freezing. They are comparable
low positions,not identical depth:projected left-knee angles101.46°/92.02°.
Expected positive status comes from prior source review,not an angle threshold.
These examples and their measurements were already exposed development evidence.

Existing static2D shoulder/hip caches are used;the unchanged prior formula and
the checked inverse image-transform adapter supply forward-positive inclination.
Selected target**27.02464043°**,current**30.04530099°**. Context is supplied from
this admitted source task;the policy does not automatically recognize exercise,
person,camera view or squat depth. Runtime comparison consumes current geometry
and a stored criterion,not a second trainer image.

Before executing the policy,each reference midpoint x/y was perturbed independently
by±1delivered-input pixel. All16corner combinations were inverse-scaled back to
the native image plane. This produces the fixed**23.55277959–30.63816691°**band.
One pixel is an explicit sensitivity heuristic tied to the192-pixel-high detector
input,not measured detector localization error,a confidence interval or a
professionally prescribed range. Both angles were already known when the
criterion was prepared;this is not blindvalidation or independent tolerance
calibration. No numeric sweep or post-test band retuning occurred. It remains
an experimental selected-pattern match tolerance.

Within the band,the policy affirms the source-supported chest-lifted practice.
Above it,the one admitted adjustment direction is less forward lean toward this
selected pattern. Below the band,the opposite direction is not supported in this
task and stops internally rather than issuing the wrong chest-lift cue. Invalid
exercise/view/position or nonfinite values also stop internally. User-facing
outcomes remain affirmation or adjustment;no third coaching message was added.
Source ASR54.52–60.20s includes "keeping my chest up". Proposed messages are
paraphrases grounded in that source and demonstrated practice,not verbatim
professional statements. Speech fidelity/credentials were not freshly verified.
This is pattern-relative teaching,not a universal angle or a fault diagnosis for
other valid squat variations. The synthetic controls are direct angle inputs,
not new videos,rendered posture images or demonstrations of perception accuracy.

## Engineering verification and protected behavior

New isolated core module:`mirrorcoach/torso_inclination.py`;ten tests cover natural
forward-lean affirmation,specific adjustment direction,context mismatch,nonfinite
inputs,unsupported opposite-direction cases and invalid criteria. The runner
checks locked assets/code before one exclusive attempt. It recomputes the real
current angle from cached points,checks identity,then records the three decisions.
All104protected component/input files match;original stance,hip,foot and spine
results are frozen. No shared earlier policy was edited or production route enabled.

Full suite**504tests+4subtests pass**,two optional skips,one pre-existing pytest
configuration warning. No new inference,optimizer,weights,new sources,paid compute
or dependencies. Review-image generation reuses the existing temporary plotting
environment;checks verify actual angle/message and output dimensions.
Elapsed closure,hash checks and unchanged staging index are in VERIFICATION.json.
Active effort was not instrumented. These test counts are engineering evidence,
not coaching accuracy.

## Four-component status and reassessment

All four selected prototype components now have a real positive feedback example:
stance width,foot direction,hip-back positioning and torso inclination. This is
**4/4 prototype coverage**,not four fully validated coaches. Stance retains its
narrow real affirmation/adjustment examples. Feet,hips and torso still lack
measured real required-adjustment accuracy. Combined complete-video performance,
general person/view handling and other users are not established by this cycle.

Keep: the existing geometry and explicit source-derived words;training was not
needed to implement this narrow feedback decision. Freeze context and tolerance
before the actual policy run. Report real and synthetic denominators separately.
Change next: test a real supported adjustment opportunity at comparable context,
with expected direction independent of the policy. Do not silently promote
different squat depths/styles into errors or use synthetic branches as real
correction validation. The present prototype gain is one real specific torso
affirmation. Stop after the frozen cases;no automatic acquisition,model call,
training or multi-component video run follows.
