# Stance-width affirmation and adjustment: bounded milestone passes

User authorized one stance component,exactly two coaching outcomes,no tempo,
glasses/count/exercise-recognition work. Existing pose/model/rules retained.

## Actual results

| Case | Named recording / source seconds | Relative width range | Actual message | Pass |
| --- | --- | --- | --- | --- |
| U1 | UCLA — BHIP How to: Air Squat — white UCLA shirt;11.5115–12.0120 |0.5801–0.5998|Move your feet a little farther apart.|Yes|
| U2 | Same UCLA recording;12.4124–12.9129 |0.5789–0.5994|Move your feet a little farther apart.|Yes|
| U3 | Same UCLA recording;17.5175–18.0180 |1.0022–1.0419|Good. Keep your feet at that width.|Yes|
| U4 | Same UCLA recording;18.7187–19.2192 |1.0270–1.0508|Good. Keep your feet at that width.|Yes|
| N1 | Royal Navy — 2. Air Squat — green shirt/camouflage trousers;13.20 |0.6618|Move your feet a little farther apart.|Yes|
| N2 | Same Royal Navy recording;15.24 |0.9760|Good. Keep your feet at that width.|Yes|

**Baseline2/4 → updated4/4 UCLA windows. Transfer2/2.** Baseline already classified
all24selected frames correctly,but supplied no affirmation in the two matched
windows. This cycle adds that missing behavior;it does not claim improved neural
perception. Each window has exactly one message after three observations,no repeat.
A selected-window session combining U1thenU3 produces adjustment then affirmation
once each. These are separate selected source windows,not continuous full-exercise
validation. No audio was generated or live audible delivery tested.

## Frozen task and evidence

Reference-relative stance-width setup coaching only. Each recording has its own
selected same-person target. Narrower is not a universal fault;matching is not a
whole-squat correctness judgement. The app is helping match the explicitly chosen
stance. Two messages are concise source-grounded paraphrases,not verbatim trainer
quotes. Existing Royal Navy instructional provenance and ASR limits remain in
[source evidence](../../2026-11-03/stance-reference-task-v1/SOURCE_EVIDENCE.json). No new source/credential claim or transcript inference.

Cases/frames/expected outcomes,rules,messages and budget were frozen before the
new implementation/test. CONTRACT.json and EVIDENCE_FREEZE.json preserve identity.
CODE_LOCK.json binds the policy,runner,tests,contract and baseline before execution.
Original reference/comparison and one-cue gate files remain unchanged;new policy
is isolated with no production-default change. Only narrower/matches are admitted
in this pilot;the new coaching policy has no third response. Unsupported evidence
is an execution error,not automatically converted to affirmation.

UCLA's existing80-frame packet supplies24cached samples in four nonoverlapping
0.6-second windows,not four independent people or videos. Expected relations
come from previously reviewed clear intervals,not threshold-based relabelling.
Existing cached raw poses remeasured to exactly reproduce old measurements and
predictions. Both source recordings are exposed training-pool material,not sealed
validation. No official source-role changes or optimizer access.

Royal Navy13.20/14.76s cached poses are reused;15.24s is a distinct prepared frame,
not an identity match. It has tighter framing with required shoulders/feet visible.
Normalized ankle-span/shoulder-span ratio remained within unchanged0.9–1.1match
band. New overlay points plausibly follow the intended person;minimum required
visibility0.942988. This is qualitative source review,not anatomical calibration
or proof of camera/view/body-proportion generalization.

## Verification and artifacts

Existing MediaPipe0.10.21Full/configuration/asset hashes verified before zero-image
constructor preflight. **Exactly one new detection of at most three.** No retry,
training,generative calls,new video,ASR,installation,paid compute,model/threshold
retuning or access change. Existing NORM_RECT/signature warnings retained.

Ten policy tests pass;full suite475tests plus4subtests passes,two optional skips,
existing pytest configuration warning. Actual cached runner and new transfer call
verify orchestration;renderer verified through actual encoding/ffprobe assertions.
These engineering results are separate from the six source-case outcomes.

Ignored review artifacts:benchmarks/private/stance-affirmation-v1/review.html,
ucla-stance-two-outcomes-review.mp4,and case-1.png through case-6.png. Current and
reference images,source times,relative measurement and exact advice appear together.
The8-second silent review has24observed frames at10Hz plus56explicit reading-hold
frames;holds are not new observations or exercise-speed measurements. Source names
are displayed. Private media/raw landmarks stay out of Git;hashes in receipts.

## Cycle review and training decision

**Useful gain:** matched stance now receives specific affirmation while the
working widening suggestion is preserved;both outputs also pass on Royal Navy.
This completes the agreed narrow reference-relative stance milestone on these
examples. Broader professional squat-posture coaching remains open;this does not
validate all stance widths,independent people,back posture or full squat execution.

Keep grounded pose measurements,explicit target,specific two-message policy,
nonidentity transfer and cache reuse. The planned three-call allowance became
one new call because exact cached reference/narrower outputs were reusable. No
claim of exponential efficiency gain;exact elapsed effort is in VERIFICATION.json.

Training is not required to fill the missing affirmation branch,and these passing
examples expose no remaining stance-classification failure to optimize. Before
future justified training,use grounded pose+selected-reference+action supervision
and split by source/family rather than neighboring frames. This exposed tiny panel
is a regression panel,not a training/validation corpus. Show exact settings before
any new run;old12/36-update proposals remain on hold. No further experiment runs.
