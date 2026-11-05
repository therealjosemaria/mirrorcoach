# Reference guided squat posture model plan

Latest delivered reference-context-replay-v2: complete Healthfx109.60sWebM with American male audio,measurement overlays and4naturallyqueued cues. Same fitted reference bank6950ba79; known squat context supports approximate component matching without exact endpoint veto. Newtorso affirmation uses actual67.4/67.6reference matches; preserved stance/hip-start cues unchanged. All40torso samples retained,ownfamily excluded; zero newposecalls/refits/neuraltraining.631tests+4subtests pass,two skips;13protected hashes and oldStageB scores unchanged. Read benchmarks/training-runs/2026-11-06/reference-context-replay-v2/RESULTS.md,CONTRACT.json,AUDIT.md and FINAL_MEDIA.json. Final video: docs/review-videos/healthfx-approximate-reference-coaching.webm. This is a completed known-context offline replay,not autonomous arbitrary-video/live validation. Earlier failed endpoint criteria remain historical; no further experiment follows automatically.


Status: realigned proposal, 6 November 2026. This is a planning deliverable,
not authorization to run inference, fit a model or change the working coach.

## Governing objective after realignment

For this product, posture quality means conformity to context-matched accepted
professional demonstration patterns. Similarity is the operational assessment
target itself. We do not add a separate undefined universal-correctness test.

Within any compatible learned accepted region, affirm the measured component.
Outside it, select the sourced instruction that moves that component toward the
nearest compatible accepted region, within the profile's supported cue directions.
Multiple accepted variants remain valid; no exact median pose is required.
The bell means this learned empirical region, without assuming a Gaussian shape.

Evaluate three things: accepted-pattern recognition, reliable measurement of the
deviation, and instruction direction toward the selected reference. A correction
case is a visible reference-relative difference, not a required label of bad form.
No exhaustive fault catalogue or separate broad form-correctness judgement is a
prerequisite. Compatible exercise,position,view and reliable measurements are
technical requirements for a meaningful similarity comparison.

Position recognition and posture matching receive separate scores. Initial
posture fitting can use already identified bottom snapshots,then assess the
position recognizer independently. Candidate rejections count as missed
opportunities among source-admitted inputs,not removals from the denominator.
A model that affirms everything cannot pass the frozen deviation-direction panel.

The initial torso profile retains its existing chest-lift direction. This
realignment does not invent opposite instructions,extend the component scope or
authorize execution. Historical proposal records remain unchanged; updated
settings are in2026-11-06/reference-guided-posture-realignment-v2.

## End to end cycle completion contract

User clarification,6November2026: preparation,fitting,evaluation and final replay
are one complete development cycle. A frame packet,a fitted reference bank or
passing tests alone do not satisfy the requested result. Internal A/B/C checks
are not routine stopping points requiring new permission for already authorized
work. Exact data and run hashes are frozen when available before fitting.

The requested cycle result is a complete existing squat recording processed with
the newly fitted reference model,showing its actual posture affirmations and
reference-directed instructions,with the preserved stance/hip components where
applicable. The learner must supply the new torso decisions; the renderer must
not substitute hand-authored cues or silently fall back to the incumbent while
claiming the candidate worked.

Completion requires all of the following:

1. Versioned source/frame packet,fit/calibration allocation and fitted model
   artifact in private storage,with hashes and recovery instructions in Git.
2. Frozen evaluation predictions and source-admitted denominators,including
   misses,rejections,accepted variants and reference-directed guidance cases.
3. One complete video from beginning to end at normal speed,with current
   measurements,matched reference/range,deviation and actual coaching displayed.
   State exactly which sections/components were assessed; do not imply full-video
   assessment from a few selected frames. Include a complete visible squat set.
4. American male English speech embedded in that video,naturally spaced,with no
   overlapping utterances. No separate audio file uploaded. Preserve source-clock
   alignment and show why each cue was selected.
5. Full decode check,correct video/audio streams,measured nonempty speech windows,
   readable overlay review,duration verification and appropriate regression tests.
6. Final compact WebM plus source credits,result report and decision record
   published to the existing private GitHub repository; verify the remote commit
   and provide a direct watch/download link.

Preserve the working coach and historical results throughout. If data,quality,
retention or execution caps prevent a valid result,report the precise failed
stage and evidence. A diagnostic replay may show a failure but must be labelled
as such; it does not complete the working-coach milestone. No silent threshold
relaxation,budget extension,new exercise or neural fallback is authorized.

## Objective and first deliverable

Build reference-guided coaching for a selected squat position. From a clear
current pose, recognize the relevant position, compare one posture relationship
with accepted comparable examples, and either affirm that relationship or give
the learned trainer instruction that moves it toward an accepted reference.
The instruction is target-directed guidance, not a diagnosis of injury or a
requirement to name every possible form fault.

The first fitted task is **torso inclination in the bottom position of an
ordinary unloaded squat, in a comparable near-side view**. This means the
hip-to-shoulder inclination that we can measure. Standing is a position class
used to avoid applying the bottom-position assessment at the wrong time. It is
not a second posture-coaching objective. Existing stance and hip-start results
remain protected and available in the combined coach.

First deliverable: a versioned fitted reference model, reproducible frame/label
manifest, per-case predictions and critique, and one complete recorded squat
replay with overlays and American male speech embedded in the video. No separate
audio upload. No phone, glasses, movement-phase model, tempo or new exercise is
needed for this step.

## Current evidence and gaps

The latest combined engine generates five evidence events and four spoken cues
from 112 ordered cached Healthfx observations. Cue times are generated rather
than prescribed. Exercise, view, placement resets, repetition anchors and
comparable-position metadata are still supplied. Its 588 engineering tests and
four subtests do not measure general coaching accuracy.

The old torso criterion is 23.55278–30.63817 degrees around one selected
Healthfx reference. It was a pixel-sensitivity experiment, not a population
distribution. The first reviewed low core matched only 1/4 samples and the
second 3/3. Those results and historical failures stay unchanged. We must not
use the old band or old model outputs as unquestioned labels for this new task.

The source registry contains 100 unique recordings whose IDs match all 100
official split IDs. That verifies inventory identity, not frame-level posture
admission. One local packet has 45 native frames from 11 training-pool sources;
that does not establish enough comparable bottom-squat references. Exact
metadata paths and hashes are in the planning cycle's READINESS.json.

## What model we will fit

Keep the pretrained MediaPipe Full landmark detector frozen. Fit a small
**context-filtered nearest-neighbour reference model** over normalized pose
features and accepted examples. Google documents this general method for
standing/down exercise-pose recognition: image samples, landmark extraction,
feature construction and nearest-neighbour classification.
[Google pose-classification guide](https://developers.google.com/ml-kit/vision/pose-detection/classifying-poses).

The model has two linked jobs:

1. Recognize a standing or bottom-squat pose from a single observation. Neutral
   non-endpoint examples help reject other poses internally. These are still
   images, not transition-sequence training and not bad-form labels.
2. For an admitted bottom pose, retrieve comparable accepted reference examples
   and their posture ranges, evidence and trainer instructions.

This is model fitting/reference learning, **not neural fine-tuning**. It has no
learning rate, gradient updates or epochs. That distinction must appear in the
run report. It uses existing pretrained perception and learns the reference bank,
feature scaling and calibration from the new admitted data. We will not claim to
have trained a new landmark network or language model.

A neural posture model is a later option if this model shows a specific
representation, accuracy or deployment limitation. It is not an automatic extra
experiment. It would need its own objective, training settings and approval;
restarting the rejected language-model adapters is outside this plan.

## Input representation and reference selection

Each example records source ID, source hash, original timestamp, person identity
within the clip, frame/RGB hash, transforms, source role, publisher/related group,
position label, exercise variation, view, support/load, cue provenance and review
status. Numeric records include landmarks, visibility and derived measurements.
Raw media/landmarks stay private; Git keeps manifests and compact results.

Normalize translation and scale, preserve aspect ratio and invert recorded crop,
resize, padding and rotation before comparing native geometry. Normalize facing
consistently, including left/right landmark remapping when reflecting a frame.
**Do not rotate every torso upright:** that would erase the inclination we want
to assess. Camera tilt is not body inclination; unidentified tilted/oblique
examples are kept out of this first comparable-view profile, not called faulty.

Use lower-body geometry to recognize position and choose comparable references:
knee configuration, normalized hip/knee/ankle relationships and projected segment
proportions. The torso inclination being assessed is not used to select the
references for its own acceptable range. Otherwise the system could select its
answer by the very deviation it is meant to assess.

Retrieve at most one representative per known related-source family when forming
the local reference neighbourhood. Initially use three compatible families. A
long influencer video must not outweigh several other people through duplicate
frames. Publisher independence is not proof of different people; retain the
known relationship groups and disclose unknown identity overlap.

For the first position recognizer, require all three family-balanced neighbours
to agree on standing or bottom, and require the query to be inside the calibrated
class-distance limit. A nearest-neighbour vote is not a calibrated probability.
Use fit-only median/IQR feature scaling; omit a zero-spread context feature from
distance matching rather than dividing by zero. Keep the target torso angle in
the posture record even though it is excluded from reference-context matching.

Two-dimensional features are projected measurements. This profile does not claim
metric 3D angles, calibrated biomechanics or spinal curvature. Consistent
preprocessing and separation of fit/test transformations are important to avoid
leakage and incompatible features.
[scikit-learn guidance](https://scikit-learn.org/stable/common_pitfalls.html).

## Accepted patterns and what the bell means

Learn an empirical accepted region for each admitted variation/view/position,
rather than a universal Gaussian or one required median pose. Keep separate
accepted variants when their references differ meaningfully; do not average two
valid modes into an invented ideal between them.

Report median, spread and descriptive percentiles, but do not reject a rare
accepted reference solely because it is statistically unusual. For an admitted
neighbourhood, retain the union of its supported per-family reference intervals,
expanded by a documented measurement-sensitivity guard and a positive-calibration
slack. A current pose can match any compatible accepted interval.

The initial calibration proposal is one fixed recipe: compute out-of-family
positive-reference residuals; set slack to the maximum of the calibration
families' 95th-percentile residuals. This is a conservative empirical heuristic,
not a 95% correctness guarantee. Save raw residuals, units, family weighting and
the resulting value. Do not choose a universal extra five degrees.

Existing one-input-pixel perturbation analysis may inform a sensitivity guard,
but it is not a measured anatomical-error confidence interval. Save this
separately from variation among accepted examples. If landmarks are too unstable
to distinguish a useful deviation, record that coverage gap instead of solving
it by repeatedly widening the band.

## How the advice is selected

Keep a small English cue catalogue tied to source instruction and the applicable
body component, view, variation and position. It contains source words, our
paraphrase, intended direction and any known exceptions. Transcripts nominate the
theme; visible execution determines where it applies. An ASR phrase alone does
not label a frame or prove a numerical target.

For this first profile:

| Evidence | Spoken result |
| --- | --- |
| Comparable bottom pose inside a compatible accepted region | Good. Keep your chest lifted. |
| Clear excess forward inclination beyond all compatible accepted regions and the sensitivity guard | Lift your chest a little. |

The second instruction guides toward the nearest compatible accepted boundary;
it does not ask the person to copy an exact degree value or declare their whole
squat bad. Preserve more upright and more inclined accepted variations when
their context matches. A catalogue of all wrong forms is not required.

The first profile deliberately covers the existing sourced chest-lift direction.
If a different deviation requires an opposite/new instruction, record it as
outside this profile until the corresponding sourced target and applicability
are defined. Do not invent an opposite cue to fill a binary classifier output.
This is bounded coverage, not a third spoken coaching category. The only spoken
outcomes remain affirmation and corrective guidance; missing/unsupported
evidence can remain silent internally under the Evidence Continuity Principle.

Positive-reference learning can begin without faulty demonstrations. Evaluation
must still check whether guidance toward the selected target is useful. We can
use a small number of clearly visible, source-reviewed reference-relative
differences; we do not need to build an exhaustive bad-form dataset.

## Data preparation from the existing collection

The official roles stay **70 training-pool, 6 exposed diagnostics, 9 validation,
15 sealed final**. Every frame, crop, reflected version and paired view inherits
its source/related-family role. No random frame split. Sealed final media is not
opened, labelled or used for tuning in this pilot.

Screen metadata within the training pool, then select **up to 20 existing
recordings** for comparable unloaded near-side poses. Target a grouped internal
allocation of 14 reference-fit and 6 calibration recordings, with at least eight
fit families and four separate calibration families. Whole related groups take
precedence over exact counts. Both are still official training-pool sources;
the internal calibration subset does not become a fresh final test.

Select up to 18 distinct images per recording: up to eight standing, eight bottom
and two other-position images. Prefer different repetitions and visible natural
variation over adjacent near-duplicates. Aim for roughly 100 reference images per
endpoint class if the actual independent footage supports it; never manufacture
a sample count with near-identical frames. The first pilot may establish limited
coverage rather than justify broad deployment.

For each candidate:

1. Use existing section/transcript/context records to find the intended ordinary
   squat passage. Separate assisted, loaded, box and half-squat variants. Arm
   position alone is not a form fault; retain it as context.
2. Inspect the selected position with neighbouring source frames. Bottom means
   the reviewed bottom of the intended variant, not an invented universal depth.
   Select candidates before seeing the fitted model's output.
3. Correct declared video orientation. Crop to the whole person with about 10%
   margin and useful floor context; preserve required joints. Do not crop only
   the back and lose the lower-body context needed for position matching.
4. Pi prepares compact sections/frames and transform records; Mac consumes the
   checked packet. Target a longest image edge of at most 640 pixels without
   pretending upscaling restores detail. Avoid aggressive compression or rotations
   that alter the measured relation. Preserve native/RGB identities and transforms.
5. Reuse exact compatible cached landmarks. Otherwise make one frozen detector
   call per selected image. Use the existing Full model/configuration, no automatic
   Heavy/Lite/model switch or inference retries. Missing/unstable poses do not
   receive fabricated training values.
6. Freeze the frame manifest and source-linked cue profile before fitting.

Each source family contributes a bounded, balanced number of references. No sex
inference is needed. Do not teach body shape, clothing, camera projection or a
particular instructor's style as universal correctness.

## Proposed fitting settings

These settings are a proposal, not a run that has occurred. The final pre-run
report must attach exact admitted counts and hashes after preparation. All values
below are engineering hypotheses, not previously optimized settings.

| Setting | Current baseline | First proposed fit |
| --- | --- | --- |
| Perception | MediaPipe Full 0.10.21 cached static poses | Same frozen weights/configuration; verify model hashes before any new calls |
| Learned task | Hand-selected single-view torso criterion | Position class plus context-filtered accepted-reference posture model |
| Source budget | One main coaching demonstration | At most 20 training-pool recordings; target14 fit/6 calibration, grouped |
| Frame budget | Existing selected/cached observations | At most18 images/source:8 standing,8 bottom,2 other; at most360 preparation images |
| Neighbours and position admission | One selected torso reference and supplied position metadata | Three different compatible families,three-of-three position votes plus class-distance calibration; neutral/non-endpoint rejected internally |
| Feature transform | Existing recorded native geometry | Training-fit scaling only, translation/scale normalization, preserved inclination; same inference transform |
| Region calibration | One-source pixel-sensitivity band | Union of supported local intervals plus recorded sensitivity guard and fixed positive-calibration recipe |
| Fitting/optimizer | No new fit | One reference-bank fit and one calibration pass; no optimizer,learning rate,LoRA,epochs or gradient updates |
| Runtime stability | Existing queue/continuity | Two consistent posture observations within0.25s; this is a speech stabilizer,not movement-model training;2s speech gaps |
| Resources/stops | Local offline work | CPU reference fitting;0 paid compute,0 new dependencies; preserve current coach and stop on declared regression |

Reference arrays should be small enough to evaluate locally; measure their actual
size and lookup time. Do not claim Pi/phone speed from a desktop run. Existing
NumPy/runtime can support the initial fit; using a library implementation would
require confirming the package already exists or obtaining dependency approval.
No GPU or GCP instance is needed merely to store/search a small reference bank.
The proposed compressed preparation-packet ceiling is50MiB; transfer only selected
frames/sections and manifests, not whole newly duplicated source videos.

## Three bounded execution increments

**A — Prepare and freeze the posture packet.** At most20 training-pool source
recordings and360 candidate images. First two sources, at most36 new detections,
are an early input-quality check before preparing the rest. Maximum90 minutes
active effort and180 minutes wall time. Return exact admitted/rejected counts,
family allocation, unresolved cue directions and cache coverage. Insufficient
data is reported explicitly; do not silently scan the other80 sources.

**B — Fit once and evaluate.** Freeze exact data/representation/labels first;
fit one model and calibrate once on the internal calibration subset. Use at most
four representatives per exposed diagnostic source (24 images) and at most12
per eligible official validation source (108 images: target6 bottom,4 standing,
2 neutral per source,subject to actual visibility). Total A+B ceiling is
**500 new pose calls**, not500 per stage; compatible caches reduce actual calls.
Maximum45 minutes active effort and90 minutes wall time for fitting/evaluation.
No neural updates or paid compute. Seal the candidate before validation; the
validation result cannot trigger retuning or another attempt under this budget.

**C — Demonstrate in the combined coach.** After a useful B result, render one
complete existing set using the fitted torso profile with the preserved stance,
hip-start and speech queue. Reuse cached measurements where possible. At most
one recording and150 additional new pose calls if needed, maximum45 minutes
active effort/90 minutes wall time. A+B+C ceiling is650 new calls, not an
unlimited new streaming run. No change to the other two components to make the
new component pass. Publish only the final compact embedded-audio video.

These are bounded internal stages of the requested end-to-end cycle. The
completion contract governs delivery; preparing the plan itself runs none of them. Check/version a fresh execution window before resuming an interrupted
increment; no silent wall-budget reset. Do not start duplicate jobs.

## Evaluation and proposed acceptance criteria

All rates use source-admitted opportunities frozen before candidate output.
Position rejection,missing decisions and silence on an admitted opportunity count
as misses; report perception coverage separately. A reference-directed adjustment
is judged by its compatibility and direction,not an additional universal
correctness judgement. Position and posture scores are separate.


Freeze source-only judgements before candidate predictions. Reviewers need not
name a fault: labels can say accepted for this profile, or guide this measured
component toward this specific demonstrated target. Jose is the qualified user
reviewer; present short named clips and high-level questions if a disputed target
cannot be resolved from existing evidence. No new manual timestamp assignment,
separate reviewer or comprehensive fault catalogue is a prerequisite for fitting.

The first pilot's proposed checks are:

- **Position:** at least90% correct endpoint recognition on the frozen eligible
  standing/bottom examples, with at least90% in each endpoint class and zero new
  bottom-posture assessments driven solely by the frozen neutral non-endpoint
  controls. A previously grounded cue may still be spoken later within the known
  exercise,including while standing. Record per-source and per-view counts,not just pooled
  accuracy. No claim that a standing image independently proves a squat exercise.
- **Affirmation:** at least90% of eligible accepted bottom examples affirmed,
  evaluated on at least24 distinct official-validation images from at least four
  validation families; no family below75%. Report calibration separately,not
  pooled with validation. If the existing validation sources cannot supply this
  comparable-view coverage, the model can be fitted but this acceptance claim is
  incomplete. These small denominators remain a pilot estimate.
- **Guidance direction:** every emitted instruction in the frozen review panel
  must point toward the source-supported accepted target. Aim for at least four
  visible reference-relative guidance opportunities across at least two families. If the
  collection cannot supply them, fitting/positive recognition can finish but
  reference-directed guidance remains unevaluated. Do not convert synthetic cases into
  reference-directed instruction performance or quietly find new sources after seeing outputs.
- **Perturbation controls:** translation/scale/facing transformations preserve
  the intended decision; controlled extra inclination produces the expected
  reference-directed instruction. These test mechanisms, not real form accuracy.
- **Retention:** all same previously correct stance/hip/source cases stay correct;
  old failures remain frozen as history. No swapped-case aggregate scoring.
- **Delivery:** causal decisions, no speech overlap, at least2s quiet gaps, source
  evidence retained, one final video with embedded American male English speech.
  Speech may occur later within the known ongoing exercise; strict phase timing
  is not a hard pass/fail condition.
- **Efficiency:** report source counts, pose calls/cache reuse, model size, lookup
  latency on the measured machine and total elapsed/active time. Set a provisional
  CPU lookup target under100ms per prepared pose; missing that target triggers
  profiling, not automatic GPU spending or a new architecture.

In addition, record each candidate input, context, nearest source references,
current measurement, accepted interval(s), uncertainty guard, selected target,
raw decision, words and actual delivery time. Unit tests alone cannot pass this
milestone. No statistical correctness or safety guarantee is inferred from being
inside a frequently observed range.

## Failure handling and rollback

The existing combined coach remains the incumbent. New reference models live in
ignored storage with hashes and source/feature manifests. Keep the incumbent,
one temporary candidate and compact text records; do not delete earlier weights
or historical files under this plan.

Stop on unsupported instructions, lost accepted variants, a protected regression,
wrong actor/view/transform, non-finite features, inconsistent hashes or a budget
violation. Record whether the cause was input quality, reference coverage,
position recognition, comparison meaning, instruction applicability or delivery.
Change one evidenced cause in a separately proposed increment; do not repeatedly
adjust thresholds against the same failed validation panel.

If a neural model later becomes justified, propose its exact small architecture,
targets, source roles, initial weights, loss, learning rate, batch size, seed,
update/epoch ceiling, early checks and stop criteria before training. Do not
describe a nearest-neighbour fit as neural training or resume rejected adapter
branches. More references can improve coverage, but100 collected videos do not
guarantee this task has adequate usable labels or camera views.

## Later runtime path

After the offline posture task works, keep squat selected and feed live frames
through the existing pose detector, position recognizer and fitted profile.
The position recognizer determines whether a bottom-pose assessment applies;
the reference model selects affirmation or target-directed guidance. The existing
queue controls speech. A short evidence stabilizer is enough to begin; a movement
model is optional later for transitions and smoothness.

Still images can support static stance/torso relationships. They cannot establish
that hips moved backward at the start; that existing motion-based cue remains
separate. Runtime view matching, continuity resets, same-person tracking and
mirror-camera domain coverage must be tested, not inferred from generic footage.
The phone is a possible later offline runtime; the Pi is a possible existing API
host. The Mac remains development equipment. No hosting service or live integration
is created by this plan.

## Planning sources and project records

- [Google pose-classification guide](https://developers.google.com/ml-kit/vision/pose-detection/classifying-poses)
  supports landmark-based endpoint classification, not professional posture truth.
- [Nearest-neighbour model interface](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestNeighbors.html)
  documents fitting/search mechanics; package installation is not assumed.
- [Preprocessing and leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html)
  supports keeping fit/test transformations and data roles separate.
- `benchmarks/training-runs/2026-11-03/family-split-v4.json` is the authoritative split.
- `benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/RESULTS.md`
  is the preserved integrated baseline and its limits.
- `benchmarks/training-runs/2026-11-04/torso-inclination-v1/source/SOURCE_EVIDENCE.md`
  records trainer themes, view differences and ASR limits.
- `benchmarks/training-runs/2026-11-05/reference-guided-posture-plan-v1/READINESS.json`
  records the metadata-only planning audit. No new pose fitting was executed.
