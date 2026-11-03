# Unchanged stance-reference task passes all three local cases

User authorized locating/restoring the exact MediaPipe runtime,verifying it first,
then running the unchanged three-case stance test. No training or scope changes.
The previous import-failed attempt remains preserved and unmodified.

## Actual outputs

| Case | Observed relationship | Actual coaching output | Result |
| --- | --- | --- | --- |
|S1Royal Navy13.20s narrower setup versus14.76sreference|narrower|Move your feet a little farther apart to match this stance.|Pass|
|S2Royal Navy14.76s reference matched to itself|matches|No instruction|Pass|
|S3Scott shirtless outro,feet outside image|unobservable|The feet/stance cannot be assessed from this view.;no adjustment instruction|Pass|

All3expected relationship/action/cue combinations passed the unchanged scorer.
The narrower measurement was0.73805ankle-span/shoulder-span versus reference1.11520,
a relative ratio0.66181. The predeclared10%match band was unchanged. Model estimated
shoulder spans55.04/54.49pixels and ankle spans40.62/60.77pixels respectively.
Reference minimum required visibility0.9357;S1minimum0.8847. These visibility
values are not probabilities of correct anatomical placement.

The S3detector returned extrapolated body points,but ankles/feet were outside the
available image and estimated foot visibility was0.0025–0.0140. The policy rejected
the measurement and emitted no width instruction. It did not treat plausible
upper-body shoulders as sufficient stance evidence. Raw poses,measurements and
predictions are retained in reference.json,S1.json,S3.json and results.json.

Required shoulder/ankle/heel/toe positions in reference and S1overlays were inspected
before proceeding. They look plausible on the intended person and both boots;
this is qualitative review,not independently calibrated anatomical ground truth.
The S3overlay agrees that the feet are unavailable. OVERLAYS.json records ignored
native-size overlay copies and hashes. Runner initially writes to its historical
private v1directory;because the previous run had zero images,no old overlay was
overwritten. Exact copies are retained in private v2storage for durable review.

## Runtime recovery before images

A bounded search did not locate the earlier MediaPipe installation. Under explicit
user restoration authorization,created an isolated environment at
/private/tmp/mirrorpt-pose-0.10.21 using the existing Python3.12.0. Installed
mediapipe==0.10.21 and its resolved dependencies;most wheels were already cached.
MLX/repository Python environments were not modified. No new model selection or exercise
video acquisition,system/security changes or remote inference.

Before model/image execution,verified package version,dependency consistency
(pip check:no broken requirements),and both original bundled asset SHA256s:
Full landmark e9a5c5cb...d64b9f and detector9ba9dd3d...8f866c. RUNTIME.json records
full hashes,interpreter/platform and dependency versions;requirements-restored.txt
pins the resulting environment. Historical full dependency lock was unavailable,
so exact MediaPipe/model identity is established,not byte-identical historical
Python/dependency restoration. Do not claim otherwise.

The unchanged constructor-only preflight initialized/closed successfully with zero
process calls. Then reference was processed/reviewed,S1processed/reviewed,S2reused
the reference output,and only then S3was processed. Three unique image process
calls,no retries or extra frames. StaticFull settings unchanged:smoothing and
segmentation off,minimum detection confidence0.5. Existing MediaPipe feedback and
NORM_RECT warnings occurred;they were retained,not silently corrected by changing
geometry or models. Output/overlay review supports this local task only.

## Frozen boundaries and measurement limits

All original task/source hashes,image bytes,labels,cue,thresholds and implementation
hashes match. Native-size erratum recorded before v1attempt is reused:Royal640x360,
Scott384x192;no cropping,rotation or external resizing. Only restart clock/authority
changed in the copied run plan because the user explicitly authorized this attempt.
Original60-minute cap and3-detection plan retained;no automatic extension.

This demonstrates one local reference-relative setup instruction,appropriate
silence on an identity control,and visibility rejection. It is a pose-model plus
deterministic policy result,not newly fine-tuned neural coaching or a general
squat-form assessment. S1/S2share one person/recording;S2is an exact identity
control and does not test natural variation tolerance. S3is a visibility contrast,
not a second independently successful posture comparison. No population accuracy,
clinical correctness,safety/injury benefit,mirror tracking or cross-person claim.

Actual code times including construction plus pose processing were approximately
0.228s reference,0.236s S1and0.255s S3. They exclude interpreter startup,environment
restoration,manual review,speech and transport. They are not live audible latency.
No audio,phone/glasses session,tempo,count or exercise-phase feedback was generated.

## Cycle review and next bounded proposal

Positive result:this task now connects a measured visible relationship to one
specific source-grounded action and suppresses it when matched/unobservable.
It is more than a generic reminder,but remains a small exposed local example.
No protected activity adapter was loaded/updated;no activity-regression evaluation
was performed or inferred from isolation. No rejected weights were reused.

Keep the source-bound task,measurement/action separation and staged visual checks.
Keep the restored environment manifest/interpreter path so runtime selection is
verified before new budgets start. No application code changed in this recovery
cycle;the415-test/four-subtest suite result from v1is historical. The runtime was
verified here through actual dependency/hash/constructor and three-image checks.

Next proposal only:one different existing frontal setup recording with a supported
same-person reference/current width contrast,plus a nonidentical matched-stance
control,using the exact same method/rules. First admit evidence;do not force a new
source into labels or tune thresholds. No new acquisition,training,live hardware
or automatic next run. If those assets cannot support the task,report the gap.
