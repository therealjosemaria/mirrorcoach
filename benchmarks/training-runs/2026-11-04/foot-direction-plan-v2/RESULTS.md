# Foot-direction plan v2: source-conditioned current-image coaching

The user clarified that paired demonstrations are not required. V1's same-person
reference/current admission requirement is removed prospectively;v1 files and
historical stance-width results remain untouched. This is a different task:
selected squat practice plus one current image,with two coaching outcomes only.

Chosen practice:slight outward toes,as supported by existing Royal Navy,Runna and
Form First source-bound ASR. No universal degree angle or injury/fault rule.
Proposed exact messages:

- Affirmation:"Good. Keep your toes slightly turned outward."
- Adjustment:"Turn your toes slightly outward."

No reference image is required at runtime. Current shoe direction relative to
visible body/camera orientation supplies observation evidence;trainer instructions
supply the desired practice. Existing MediaPipe heel/toe29–32points,ankles and
body midline are reusable candidates. Toe-axis displacement must not substitute
for stance width,ground pressure or a calibrated floor-plane angle. Perspective,
small native shoe spans and intended-person selection remain measurement limits.

## Concrete baseline available now,not run

|Case|Named current image|Expected outcome|
|---|---|---|
|FD1|Form First — black-shirt squat demonstrator,30.708667s|Specific affirmation|
|FD2|Runna — foreground woman in black,16.76s|Specific affirmation|
|FD3|Royal Navy — green shirt/camouflage trousers,14.76s|Specific affirmation|

Each inspected current image independently shows apparently outward shoe direction
under the selected source practice. Source packet/frame hashes are frozen in
PLAN.json and mechanically verified. These are3exposed training-pool recordings,
not fresh validation. Form First's exact prepared JPEG remains in its local tar;
no new extraction,crop,resize or source preprocessing occurred. V1EVIDENCE.json
contains source provenance/ASR windows and all9previously inspected images.
ASR was not independently heard;presenter credentials were not verified.

This is ready to propose as a bounded current-image POSITIVE baseline. It is not
blocked by absence of same-person pairs. It measures affirmation on following-
practice examples. It cannot measure correction discrimination:an always-affirm
policy could pass all3. Among the reviewed images,no clearly nonfollowing toe-
direction label is independently supported. Navy's narrower-width frame must not
be relabelled as wrong toe direction. Any supported individual nonfollowing image
can test adjustment later,without a matched pair or wrong-form catalogue.

Proposed future cap:30minutes,at most3new pose detections,0generative calls or
training. First freeze the single-image observation-to-practice rule/configuration
and verify existing runtime/assets;then test each current image independently.
Reuse exact cached Navy pose if identity/configuration match. Score grounding and
message separately;do not call positive-only success a complete foot-direction
component pass. No further source search,threshold tuning or model execution is
authorized by this planning record. No current inference,training or downloads ran.

## Concrete cached feature check

No new detector call:existing Royal Navy shoulder/hip midline and heel/toe points
were used to calculate outward projected displacement. At14.76s the two shoe axes
have outward displacements5.37and5.06pixels;at13.20s they have5.50and1.96pixels.
Both look outward in this projected criterion even though width differs. This
reinforces that the narrower stance must not be called a toe-direction failure.
These are image measurements,not toe-yaw angles or an accuracy benchmark.

Ready implementation pieces:source-conditioned two-message policy,current-image
input,existing heel/toe/body features,and3following-practice examples. The next
bounded test can check landmark/feature agreement on those inputs immediately
after execution authorization;no paired-demo gate is required. Complete correction
validation still needs a visibly nonfollowing current example. That is evaluation
coverage,not runtime impossibility and not an automatic need for training.

## Final readiness clarification

Foot correction implementation is NOT ready from source prose alone. The exact
missing factor is a frozen camera/body-aware current-image decision rule connecting
shoe-axis observations to the selected toe-out practice. Outward screen sign alone
is insufficient because perspective can make forward-facing feet splay. Available
features and source-backed messages support a bounded criterion-definition and
positive/affirmation-baseline proposal;they do not yet justify automatic turn-out
corrections. This is separate from the evaluation-coverage gap and does not revive
a paired-reference prerequisite. No inference or training ran.
