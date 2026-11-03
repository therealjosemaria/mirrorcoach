# Healthfx side-view squat — fixed-knee landmark inspection

User authorized the same two images, a consistently selected leg, point overlays
and a relative bend comparison. Limits:one existing pretrained pose configuration,
two still detections total, no retries/training/new images,30minutes active effort.
No model input crop. Full-body images at native64.600s(A)and67.300s(B)retain the
hashes from the prior probe and exposed source t_QsjDtqHN4. No fresh validation.

StageA inspected both model-labelled leg chains for selection only. Cyan/model-left
aligned with the larger foreground leg; its knee/ankle visibility about0.97/0.98,
versus about0.29/0.40on the largely occluded model-right chain. Locked model-left
indices23,25,27before stageB inference. No independent best-side selection inB.

| Image | Fixed chain | Minimum visibility | Estimated projected internal angle |
| --- | --- | ---: | ---: |
| A —64.600s | model-left hip/knee/ankle |0.969|160.6degrees|
| B —67.300s | same indices |0.956|92.0degrees|

The overlays plausibly align the same foreground leg in both images. B's smaller
internal angle agrees with visibly greater bend. This is a local positive
perception/geometry result, not coaching competence or independent anatomical
accuracy. Model-labelled left is not independently verified anatomical identity;
we support visual consistency for this pair, not continuous tracking between them.
Visibility is a model score, not probability that a point is correct. No ground-
truth pixel-error measurement, 3D joint-angle calibration or form verdict.

The installed MediaPipe0.10.21Full and detector hashes match the previously used
DC-006assets. Still-image mode enabled and smoothing disabled to avoid inventing
tracking across separated images. Model input remains original384x192RGB; enlarged
hip-to-foot plots are visual inspection only. The model produced its standard
NORM_RECT/IMAGE_DIMENSIONS warning; retain that precision limitation. No new
model/dependency download or installation, no step152/VLM call, no optimization.

390engineering tests plus four subtests pass, including three new tests for fixed
chain indices, aspect-correct image geometry, low visibility/out-of-frame refusal
and straight-versus-bent controls. These do not establish model landmark accuracy.

Annotated plots remain local/ignored:
- benchmarks/private/knee-landmark-inspection-v1/A-selected.png
- benchmarks/private/knee-landmark-inspection-v1/B-selected.png

Raw A/B landmarks, source/model hashes, fixed selection, measurements and visual
review are published as text. Re-render from saved landmarks and restored original
images using the script's plot function, without rerunning inference. No media,
weights, source transcript cache or private workout database is in this commit.

Keep/change/stop:keep this relative observation as a demonstrated prerequisite
on one exposed pair. Do not infer correctness, absolute joint anatomy, stable
video identity or new-person accuracy. No training or cue generation follows.
A next separately scoped increment could check the same mechanism on one different
eligible recording. This completed test does not authorize that next extraction.
