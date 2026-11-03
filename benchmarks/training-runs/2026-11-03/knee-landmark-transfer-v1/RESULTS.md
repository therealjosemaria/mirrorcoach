# Athletic side-view squat — transfer check blocked before detection

Question: does the unchanged pretrained Full pose mechanism transfer the fixed-leg
relative knee-bend observation to one different existing recording?

**Result: inconclusive; no model observation was obtained.** This is an execution
failure, not evidence of transfer success or a wrong knee-bend prediction.

Named clip: **Athletic side-view squat — grey top and maroon trousers**,
source WTaypN04omQ, unit back-athletic-side-cycle. The existing full-body images
at native23.100s(A)and24.800s(B)were hash-checked and visually reviewed before
inference. A appears nearly upright; B is visibly lower with greater knee bend.
The expected comparison, source hashes and pass/stop criteria were frozen in
packet.json and CARD.json before the attempted initialization. Training-pool
source, historically exposed development diagnostic; not fresh validation or a
sealed source. No replacement recording or images were selected after failure.

The existing MediaPipe0.10.21Full/detector assets matched the historical DC006
hashes. Configuration unchanged: static images, complexity1, smoothing off,
segmentation off, minimum detection confidence0.5. No input crop. StageA launched
in the restricted terminal sandbox; the Pose constructor failed in graph.start_run
with a kGpuService/NSOpenGLPixelFormat initialization error. detector.process was
never reached. One failed initialization, zero processed detections, no A/B
landmarks, no selected chain, no measured angle, no stageB or retry. Sandbox or
display access is a plausible cause, not independently established. This is not
an absent-person or low-visibility model result.

The predeclared30-minute/two-detection cap was respected; failure.json records
elapsed time since card freeze (preparation was conservatively reserved10minutes).
No training, VLM/teacher calls, downloads, paid compute, pose-model replacement,
checkpoint modification, new media transfer or live-device work occurred.

Small runner change: accept a frozen named two-image packet, check image hashes,
and bind the packet and runner hashes across stages. Two new mechanism tests
cover packet identity/title/hash changes and extra/duplicate-image rejection.
392tests plus four subtests pass with the one existing pytest configuration
warning. These tests do not establish landmark accuracy or coaching quality.

Review: selecting and freezing one existing same-view pair kept scope small, but
runtime access should have been checked before invoking the detection stage.
Keep the named pair and frozen expected comparison. Stop this run as inconclusive;
do not count it as an accuracy failure or silently rerun. A future separately
bounded attempt should first verify constructor-only runtime initialization in an
appropriate approved execution context, with no image inference, and then use the
same frozen pair. No training or new recording is justified by this failure.
Raw images, generated caches and weights remain outside Git; only code, tests,
source/model hashes, the card, failure and compact verification records publish.
