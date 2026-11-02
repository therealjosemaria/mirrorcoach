# Mirror PT: minimum personal trainer contract

Updated 30 October 2026 following the user's review of the blueprint. This
supersedes counting-only milestones as a definition of a useful product. The
prior blueprint remains a staged implementation proposal, not a completed system.

Experiment design, proposed model/optimization settings, early stopping, orientation
and transcript quality checks, memorization diagnostics and whole-pipeline review
are specified in `TRAINING_PROTOCOL.md`. This is a planning contract; the initial
experimental image classifier does not yet implement that protocol.

31 October direction update: prioritize learning reviewed acceptable posture and
tempo patterns. Rep/set counts support tracking; they do not define coaching
quality. A catalogue of faults is not a prerequisite for this reference-learning
route. This supersedes the earlier required two-fault training proposal.

## Scope and priorities

Long-term purpose: a gym personal trainer that recognizes workout activity and
exercise, measures repetitions/sets, execution tempo and observable form, and
provides useful feedback through glasses. First supported exercise: bodyweight
squats in an explicitly supported mirror view. Form is the highest priority.
Form, tempo and counts must all meet agreed acceptance criteria before a useful
trial release is claimed. Component experiments can precede that release.

The initial model must distinguish the supported exercise from rest/unrelated
movement and uncertainty. Broad automatic recognition across gym exercises is a
later expansion. Selecting squat before the set is an acceptable initial workflow;
that selection must not make every observed motion count as a squat.

## Required outputs

For each set and repetition, retain capture timestamps, boundaries, phase timing,
completion/partial status, supported fault observations, confidence/visibility and
the issued cues. Track performed repetitions separately from acceptable-form
repetitions; do not hide a performed repetition because it contained a fault.
Never call every completed repetition good form by default.

Tempo means descent duration, bottom pause, ascent duration, top pause and overall
rep duration, in seconds. Compare execution with a selected or reviewed target;
speed alone does not determine good form. Estimate phase timing from capture
timestamps, not processing rate, and validate on slow/fast reps and long holds.

Sets are configurable rather than assumed to be three sets of six. Support
activity/rest segmentation and keep partial/interrupted sets. A pause is not
unambiguous proof that a set ended; combine the planned workout, movement history
and an explicit voice confirmation/manual correction where necessary. Automatic
set segmentation accuracy must be measured separately from rep counts.

Learn acceptable posture trajectories and tempo profiles from reviewed reference
demonstrations, conditioned on the intended squat variation and supported view.
Guide toward a suitable reference only when the observed difference and cue are
supported. Distance from a reference is not a fault diagnosis or a safety score.
Acceptable unfamiliar execution, body proportions, occlusion and viewpoint changes
can all change that distance. Permit uncertainty/abstention. A broad similarity
score is insufficient justification for a specific anatomical correction.

## Data and evaluation changes to the blueprint

Annotate accepted posture references, intended variation/tempo, activity, phases,
rep events, set/rest boundaries, visibility and uncertainty. Specific deviations
may be annotated when useful for evaluation; exhaustive fault training is not
required. Include correct execution at varied tempos, prolonged holds, partial
reps, interruptions, occlusion and unrelated gym movement. Labels for movement
speed must not be invented from a clip's exercise tag. Split by person/source
before all derived crops/windows/augmentation; preserve an untouched test set.

Evaluate together: reviewer agreement on posture guidance, false reassurance,
unnecessary corrections, reference acceptance across people/valid variations,
rep event/totals,
set boundaries/totals, phase/rep timing error, abstention and coverage. Report
per-person/view results, uncertainty, latency, RAM, sustained throughput, energy
and model size. Add robustness checks for holds, partials, missing frames and
mirror/head motion. Acceptance thresholds for tempo and set tracking must be
agreed before final training/evaluation; they were missing from the first plan.

Optional sex/gender information is self-reported and separately consented. Do not
infer it from video, require it for motion assessment or equate it with technique.
Collect diverse body proportions, mobility, clothing and ability; evaluate subgroup
coverage where consented labels and enough independent examples support it.

## Multimodal training material

Use permitted videos, ordered timestamped frames, still photos, timestamped speech
transcripts and written coaching guidance/reports together. Video supplies motion
and timing, photos supply static posture evidence, and text supplies descriptions
and teaching context. Isolated images cannot establish tempo or repetition counts.

Prepare each source once: check permitted use and provenance; obtain available
captions or transcribe audio; preserve raw text and a corrected version; align
speech spans with video timestamps; detect relevant demonstrations; create padded
body crops; retain ordered frames/pose features and source-to-clip timestamp maps.
Track transcription/alignment uncertainty. Narration can lead or lag a demonstration,
refer to an offscreen example, negate a fault, or accompany a deliberate mistake.
Video titles, transcripts and descriptions therefore propose labels rather than
proving the visible person's execution. Keep intended instructions and observed
movement as separate fields. Derivatives retain the source's applicable restrictions.

The unit of supervision is a timed segment and a structured report. Its record
contains source/person/recording identity, exercise/view, original and clip times,
transcript spans, relevant written guidance, observed phases and rep/set events,
measured phase durations, specific observed faults with intervals, visibility,
uncertainty, proposed short cue and reviewer status. Store unknown values as unknown,
not as good form. Do not assign every frame the video's overall good/bad label.
Keep photos without sequence timing out of count/tempo supervision.

Evaluate an existing multimodal model offline as an optional annotation assistant
or teacher. It can propose structured reports from video and text, with consistency
checks and human/qualified review of fault definitions and sampled annotations.
Do not treat generated reports as independent ground truth or use the same model
as sole labeler and evaluator. Match reviewer effort to ambiguous/high-impact cues.

Reuse/fine-tune pretrained representations where justified, then train a compact
temporal model from reviewed visual/pose supervision. Text-assisted teacher outputs
may be distilled into the small model if they measurably help. Do not assume a
small pose classifier can directly consume paragraphs; choose an explicit compatible
training objective/architecture before combining modalities. The gym model must
operate without source tutorial transcripts or reports. User-selected exercise and
tempo targets may be inputs, but are not evidence of the observed execution.

Compare a fixed visual/pose baseline with the text-assisted training variant using
the same independent visual-only evaluation and comparable training budgets. Measure
form precision/recall, count/set accuracy, timing error and runtime. Keep a variant
only if its benefit justifies annotation and compute cost. Group all transcript,
photo, frame and report derivatives with their original person/recording split;
teacher training and prompts must not expose held-out answers. Evaluation reports
and answer-bearing captions must never become inference inputs for scored trials.

## Runtime and feedback

Preferred production route to validate: glasses capture -> phone-local compatible
pose extraction and small temporal model -> phone speech through glasses. No
internet inference dependency once the supported model is installed is a target,
not yet a verified property of the complete DAT app. Optional downloadable exercise
packs should share a pose backbone and include model version, feature contract,
supported views/faults and integrity checks, with rollback to a working version.

Pi-hosted API remains useful for research and trials. Use the same feature/model
contracts across local and API inference. Keep inference transport replaceable;
do not require the home Pi or continuous internet for the eventual gym product.
Benchmark phone inference before building extensive remote infrastructure. Mac is
development-only. No arbitrary on-glasses model installation is assumed for Gen 1.

Use quantization, pruning or distillation only when needed and validate against
the accepted reference on the target device. Compression does not guarantee equal
accuracy or lower latency. Measure the whole pose-plus-temporal-model pipeline,
not only the tiny classifier head. Preserve a floating-point reference.

During movement, prioritize short timely cues; after each set, summarize counts,
tempo and supported form observations. This hybrid reduces distracting speech.
Start with complete saved-video evaluation, then streaming replay using past/current
frames only, then physical integration. Preserve original timestamps; never use
future frames in a purported live result. Measure capture-to-audible delay and
discard stale responses. Quantify tracking loss, battery and offline behavior.

## Iteration discipline and completion

Phone, iPad and glasses access is infrequent. Physical gym-floor trials are
reserved for significant milestones, not routine model iterations. Keep developing
offline while devices are unavailable: acquire permitted exercise footage, verify
labels, trim/crop, extract/cache features, train, evaluate and replay causally.
Online influencer footage is a candidate source, not automatic permission to
train or proof of correct execution. Preserve diversity and independent tests.

Before requesting a full physical trial, prepare all of the following:

- An identified candidate checkpoint and a runnable candidate build, with completed
  available build checks and a previous working version retained for rollback.
- Independent-video results for form, tempo and counts together, measured against
  the agreed offline acceptance criteria, including rest, holds and partial reps.
- Causal streaming replay with timestamps, gaps and stale-response handling checked;
  offline full-clip prediction is not a substitute for this check.
- A short test script specifying setup, exercises/reps, user actions, pass/fail
  criteria and diagnostics, so scarce device time answers concrete questions.

No complete integrated candidate currently passes this readiness gate. Document
specific remaining offline failures rather than repeatedly requesting the phone.
Public-video success still cannot establish mirror/glasses accuracy. If an
unresolved capture, view or feature-compatibility issue prevents useful offline
progress, propose the smallest targeted capture/diagnostic session needed,
explaining the blocker and the intended evidence. Do not defer all mirror-domain
evidence until after expensive training if a small earlier sample is necessary.

For every experiment, record: bottleneck, hypothesis, baseline, change, fixed
evaluation, result and next decision. An iteration should seek higher useful
quality or lower latency/resource/development cost; improvement is measured, not
promised. Keep the best validated model if a new candidate regresses. Fix the
identified failure before scaling data, epochs, GPUs or architecture breadth.

Reuse verified hardware integration, feature caches and provenance. Stop repeated
failed sweeps without a new hypothesis. Keep concise negative decisions, useful
checkpoints and reproducibility material; remove disposable bulk once verified.
Do not delete independent test cases merely because a model performs poorly.

Completion requires supported form feedback, tempo measurement and accurate
rep/set tracking together, followed by a five- then ten-repetition hands-free
mirror demonstration and repeat-session evidence. Wider public trials need clear
scope, consent/privacy controls, a way to correct outcomes and evidence beyond
one user. No safety or injury-prevention guarantee is implied.
