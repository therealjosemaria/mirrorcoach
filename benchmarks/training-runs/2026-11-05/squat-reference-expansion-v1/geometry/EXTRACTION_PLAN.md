# Reference-only native geometry preparation

## Frozen boundary

Root approved preparation, not image inference. At most66new pose calls, no
retries, no training, no model/dependency changes. This preparation selects45native
candidate frames from11of the12reference-development recordings; Hinge Health's
deep mobility-stretch variation is excluded. The eight development-test recordings
are not opened or processed here. Official source roles remain unchanged.

`NATIVE_PREPARATION_PLAN.json` pins existing reviewed times, source hashes and
reference roles. `prepare_native.py` runs only on the Pi: verify each source hash,
read its actual decoded-frame PTS ledger, select the first source frame at/after
each requested time(with1microsecond float tolerance), and extract native PNGs.
No crop,resize or padding is applied. Frame index,actualPTS,native dimensions and
encoded/RGBhashes are recorded. Native frames are candidates, not automatic model
admission. Cap:20MiB reference archive, within root's30MB combined reference/test
transfer allowance; report actual size before transfer. Do not transfer originals.

## Zero-image runtime gate

Existing `/private/tmp/mirrorpt-pose-0.10.21/bin/python`, MediaPipe0.10.21Full,
static_image_mode=True,model_complexity=1,smooth_landmarks=False,
enable_segmentation=False,min_detection_confidence=0.5. Verify both model assets
against the unchanged dense-replay contract before constructor creation.
`preflight_runtime.py` replaces process() with a forbidden-call guard, constructs
and closes the detector with zero images, then restores the method. Actual check
passed; see RUNTIME_PREFLIGHT.json. It authorizes no image calls by itself.

## Required admission before root's image go

Root must freeze the exact eligible frame list and any intended-person/panel crop,
including retained-pixel hashes and coordinate transforms. Runna needs the woman,
Form First the black-shirt demonstrator, CrossFit the distant intended participant,
Nerd Fitness the woman, and Canberra a named panel. Do not let another person or
another panel silently supply the pose. Omit a candidate if useful input cannot
be defined within this plan; do not hunt replacements or resample after output.
Reuse old pose results only if native input pixels,model and configuration match
exactly. A reused image-only result cannot supply absent world landmarks.

## Measurements and groups

- Front stance setup: shoulders11/12,ankles27/28 with the existing visibility/span
  rules. Report pixel spans and ratio,source/context. Do not average standing and
  lowering samples as independent normative people. Healthfx49/50are narrower
  setup examples, not positive target contributions;55.2is its selected target.
- Front-oblique stance: keep UCLA,Runna,FormFirst,Emily separate from near-front
  cases and preserve actor/view changes. A descriptive source median is not a
  universal calibration or proof of technique correctness.
- Torso: existing hip-midpoint to shoulder-midpoint inclination relative to image
  vertical; preserve aspect ratio,view,depth and left/right orientation. Do not
  measure spinal curvature. Healthfx65.6667is the admitted near-side low reference;
 69.4is lowering,not established comparable bottom. Washington38/40are standing,
 Emily125.52/128.36rear-oblique holds,DrCarl103a personalizedstance comparison,
 and152earlyhipinitiation. These do not justify one pooled low-torso angleband.
  Canberra panels need their own view/depth labels before any low reference use.
- Feet/hips: preserve existing raw rules and thresholds. New frames may expose
  coverage/mismeasurement, but no automatic retune follows. Source variation must
  remain explicit: some trainers permit forward toes, some slight turnout, and
  others demonstrate greater turnout. A toe-out rule is a selected practice,
  not permission to diagnose all forward-toe squats as wrong.

Group summaries should weight source/publisher/context, not each repeated frame
as an independent person. Descriptive ranges/medians are allowed only within
admitted comparable groups; no singleGaussian assumption. If the group is too
small or context-mismatched, report that limitation instead of inventing a range.

## Execution and stopping after a separate root freeze

Record a call ledger before process(). One attempt per frozen admitted input.
Missing pose,wrongactor,cutfeet or lowvisibility are recorded without retry;
unsupported geometry supplies no correction or fresh evidence-free affirmation.
Stop on changed input/modelhashes,budget violation or systematic wrongactor error.
Keep raw measurements separate from retained stance state and spoken advice.
The first extraction outcome is reference geometry, not a coaching-accuracy pass.

## Preparation checks

Five small tests cover source-index selection,timestamp tolerance,missing/duplicate
frames,official/batch roles,forbiddenvariation,frozen timestamp membership,caps
and no implied image authority. First test run exposed an incorrect test fixture
(the allegedly forbidden time was actually allowed); fixed to an unreviewed time.
Second run:5passed with the existing pytest configuration warning. Actual native
packet preparation will validate source hashes,frame counts and archive cap.
