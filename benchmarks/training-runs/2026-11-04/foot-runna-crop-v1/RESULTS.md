# Cropped Runna foot-direction test: actual affirmation passes

The user explicitly authorized one crop of the existing Runna woman image and
one new detection,without training. This is a new bounded attempt;the original
FD2wrong-person failure and FD3unrun status remain unchanged.

**Actual feedback:** "Good. Keep your toes slightly turned outward."

|Check|Actual result|
|---|---|
|Intended person|Woman selected;native overlay inspected|
|Model-left outward component|0.4384836474|
|Model-right outward component|0.2075782759|
|Expected positive-case outcome|Affirmation;PASS|
|Image calls|Exactly1of1allowed;zero-image constructor preflight|
|Real adjustment accuracy|UNMEASURED|

## Frozen input and unchanged method

**Video:Runna squat demonstration — woman in black beside male trainer — source
16.76seconds**,P-yaD24bUE8. Same exposed training-pool image as originalFD2.
Original854x480JPEG SHAec9a3bf096736bf592c613408f057d91c365f4da688cce6c33e4d2eee28f60c3.
Source was visually inspected before one rectangle was selected:
**left280,top25,right450,bottom480**. Output170x455RGBPNG retains the complete
woman,shoulders/hips/bothshoes and context,excluding the male trainer. A tiny
mirror-edge fragment is not a complete competing person. No alternate crop,
rotation,resize,padding,new source or generative image edit occurred.
Decoded crop pixels equal that exact original RGBregion;file and pixel hashes
are frozen in CONTRACT.json before inference. Private PNG/raw points/overlay stay
ignored and out of Git. This local crop was explicitly authorized;no new Pi source
preprocessing or transfer was needed.

The original normalized woman hip box[0.25,0.25,0.53,0.85]was intersected with the
crop in sourcepixels,translated and normalized. The mapped box is
[0,0.2087912088,1,0.8417582418]. This wrapper-coordinate change preserves the same
source actor region;the previous trainer lies outside the crop. CROP_REVIEW.json
and CODE_LOCK.json were written before detector execution.

Exact existing MediaPipe0.10.21Full/configuration/assets,foot rule,basis,messages,
visibility0.6and epsilon1e-8remain unchanged. The single-current-image rule uses
estimated3Dbody-relative heel-to-toe outward components;no runtime reference image.
Both positive components select the frozen affirmation. No model retuning,training,
new thresholds,actor-selection algorithm or prompt/model sweep was introduced.

## Evidence review and verification

Required shoulder/hip/ankle/heel/toe overlays follow the intended woman and shoes.
Minimum required image/world visibility0.9056273699. Estimated heel-to-toe lengths
are0.15017/0.14337metres;vectors are finite/noncollapsed and body axes orthogonal.
This is model-derived geometry and qualitative overlay review,not calibrated
floor/toe yaw or a probability of anatomical correctness. Source ASR practice
support/provenance limits remain in the prior plan;no new credential claim.

Existing constructor initialized/closed withzeroimages before exactlyone
process call. No retries,extra inference,training,generative calls,downloads,
installs or shared-core edits. Existing MediaPipe signature/NORM_RECT warnings
are retained. Full raw image/world points are private;ACTUAL.json records exact
output and compact model evidence. OVERLAY_WORLD_REVIEW.json records review.

Three isolated runner checks pass(actor-box transform,exclusive attempt guard,
source-region trainer exclusion). Actual preflight/inference verify the runner.
Full suite494tests+4subtests pass,two optional skips,existing configuration warning.
All42protected stance/hip/prior-foot files and new code/input locks match their
frozen hashes. No Git operation was performed by this worker;root handles scoped
publication. Exact elapsed effort and hashes are in VERIFICATION.json.

## Keep / change / stop

The crop resolves this frame's wrong-person blocker and gives the expected
specific affirmation under unchanged foot logic. Keep the result as additional
positive foot-practice evidence;do not call it a full foot milestone or general
person-selection solution. Different crop framing may alter estimated pose;this
is not proof of a universally accurate3Ddirection model. Real nonfollowing-
practice/adjustment accuracy remains unmeasured. OriginalFD1/FD2/FD3history and
working stance/hip components are preserved. Stop after the single authorized
call;no automatic next case,crop,model change or training follows.
