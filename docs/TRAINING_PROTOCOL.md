# Mirror PT experiment and training protocol

Planning specification, 30 October 2026. These are proposed starting settings,
not a claim that they are optimal or that the existing experimental runner
implements them. Resolve dataset coverage and freeze each experiment configuration
before execution. Product contract: `PRODUCT_REQUIREMENTS.md`.

31 October direction update: accepted-reference learning is now the primary
posture/tempo route. The earlier supervised fault-head/BCE proposal below is
historical, not a prerequisite or the current default. Begin with reviewed
acceptable demonstrations; counts support tracking. The independent evaluation
must still test guidance reliability, unfamiliar acceptable motion, visibility,
and meaningful departures. Do not interpret a constant "good" classifier as
reference learning. See `../research/REFERENCE_LEARNING.md`.

1 November governing clarification: positive/recommended reference examples drive
learning; bad-form or necessary-correction examples are not required before fitting
or testing positive-reference feasibility. Do not turn later corrective-feedback
validation into a corpus-learning blocker. Preserve variation/loading/pulses/holds,
phase/view/confidence and expert-reference quality. Empirical frequency is not a
universal safety/correctness criterion; multiple modes and unsupported coverage
remain explicit. See the current `../research/REFERENCE_LEARNING.md` and `../AGENTS.md`.

Exploratory typical-motion learning may use licensed exercise-labelled demonstrations
with assistant-checked visual suitability, explicitly marked provisional and
development-only. Qualified technique acceptance is required for a validated
best-practice/correct/safe claim, not as a prerequisite for every local reference
experiment. Preserve quality provenance, rights/context/visibility gates and
source/person grouping; never silently promote provisional examples to approved
references or interpret coverage distance as a corrective verdict. DC035 applies
this clarification to the over-restrictive exploratory gate in DC034.

## Development cycles: bounded steps toward the product

A **development cycle** is one bounded, evidence-producing pass through the relevant
parts of the pipeline: data preparation, baseline, targeted experiment, tests and
retrospective. Number cycles DC-001, DC-002, etc. Model training is one possible
activity inside a cycle, not the definition of the cycle. A data-access or label-
quality cycle can be useful without training. Link it explicitly to the eventual
integrated form, tempo and rep/set capability.

Before execution, write a cycle card containing:

- Primary question and the product bottleneck it addresses; one main hypothesis.
- Existing baseline and fixed evaluation material/metrics; proposed success gate.
- Exact in-scope work and exclusions. Bound distinct sources/people, source and
  retained clip minutes, still images, annotations and preprocessing variants.
- Maximum model/configuration runs, seeds, epochs/optimizer steps, wall time,
  storage and compute/spending budget, plus any account/reviewer/device dependencies.
- Completion criteria, early-abort conditions and what happens when a limit is hit.
- Expected artefacts: manifest/labels/features as applicable, configuration,
  evidence/report, failure examples and decision. Keep bulk material gitignored.

Reaching a bound ends execution and triggers review; it does not authorize quietly
expanding the collection, experiment sweep or cloud bill. Close as answered,
inconclusive or externally blocked, with the actual reason. A further attempt is
a revised/new cycle with a new hypothesis or explicit change to the bound. Do not
hide wasted effort by repeatedly renaming identical attempts. An inconclusive
cycle can justify a better measurement rather than more training.

At closure, reconcile inputs and outputs: which source videos, original durations,
retained intervals and crop/orientation changes; sampled photos/frames; transcript
spans/corrections; annotations/features used; rejected items and reasons; actual
training runs/settings; tests and held-out results; runtime/resource costs. Reference
manifests and hashes instead of duplicating large logs. Distinguish independent
people/recordings from correlated frames. Record missing evidence and unresolved
uncertainty rather than interpreting them as success.

The retrospective must answer:

1. Did this move us closer to integrated form, tempo and counting? What measured
   evidence supports that, or what uncertainty did it resolve?
2. What worked, failed or remained unknown, and why? Separate observed causes
   from hypotheses and component gains from whole-product acceptance.
3. Where did time/compute/reviewer effort go? Which steps were redundant, unreliable
   or unsupported by benefit, and which necessary checks should remain?
4. What will we keep, change, remove or replace in the next cycle? Specify at least
   one concrete efficiency/quality action, or explain why no change is justified.
5. What is the next smallest question, its success measure and its boundary? Scale
   only the component whose evidence supports it. Preserve the best working reference.

The next cycle begins by checking whether the previous retrospective's action was
applied and whether it helped. Review the entire pipeline for each closure, but
rerun only the checks affected by changes or unresolved risk; do not redo passed
hardware setup or rebuild unchanged feature caches as a ritual. A cycle can be
complete while the candidate model is rejected and the product remains unfinished.

Jose requested a thorough methodology checkpoint after DC-003. The completed
cross-cycle review is `../research/METHODOLOGY_REVIEW_DC-003.md`, including DC-004
evidence and the accepted-reference strategy change. Apply its next-experiment
gate before another model experiment. At future major checkpoints or strategy
changes, review objectives, data, ML, evaluation, reviewer workflow, deployment
and effort together. Lead user updates with working product capabilities and
remaining bottlenecks; cycle numbering is traceability, not product readiness.

### Proposed first bounded cycle after planning

DC-001: determine whether accessible, permitted squat footage and reviewed labels
can support our required form/tempo/count supervision before more training.
The existing image-classifier/video-replay results are the baseline, including
their failure outside the image sample. This proposed cycle does not reset or
erase that work and has not started automatically by being documented.

- Inspect at most two primary dataset/source collections, with at most three
  documented access attempts total before switching to a data-access decision.
- Cap the pilot at 12 short motion clips across at least four identifiable,
  independent people, at most six retained minutes and 100 MB of fetched pilot
  media; inspect metadata/indexes before full downloads. If these limits cannot
  supply adequate examples, report the coverage gap rather than training anyway.
- Target reviewed rep/phase timing, rest/holds and examples of the two proposed
  faults plus acceptable execution. Unknown/ambiguous labels remain unknown.
  A small pilot need not establish statistical reliability or final accuracy.
- One preprocessing/feature configuration; no broad model sweep or cloud job.
  At most one diagnostic baseline replay if labels and feature compatibility allow.
- Bound active work to one four-hour work block; external access/reviewer waiting
  is recorded separately and does not justify unrelated scope expansion.
- Finish with coverage/quality and access evidence, a small verified manifest,
  a feasible reviewed-label plan, unresolved dependencies, and a go/revise/stop
  decision for a subsequent training cycle. Lack of qualified annotation review
  cannot be silently replaced with model-generated ground truth.

These pilot limits are starting proposals, not optimal dataset sizes or release
acceptance criteria. Set later-cycle limits from observed coverage, learning curves,
cost and failure analysis. Training-cycle budgets use the optimization protocol
below, narrowed further when a small diagnostic can answer the question.

## One iteration includes the entire system

Every iteration records a hypothesis and bottleneck, source/label/data versions,
preprocessing/feature versions, split IDs, model/checkpoint identity, configuration,
seed, environment, compute/time/cost budget, baseline and promotion criteria.
Review acquisition, annotation, preprocessing, training, evaluation, runtime and
feedback together. A model change cannot repair incorrect timestamps or labels.
An iteration may deliver a useful rejected hypothesis; it need not produce a new
deployed model. Keep the best validated reference and a concise decision record.

## Data admission and quality

1. Verify usable access, source identity, permitted use and attribution. Public
   discovery or authenticated YouTube/Instagram access does not itself establish
   training rights. Do not request passwords in chat or collect unrelated account
   data. Use authorised sessions only for the requested discovery/access scope.
2. Inventory distinct people/recordings, viewpoints, exercise variations, actual
   fault occurrences, correct examples, rest and partial/held repetitions. Check
   imbalance by people and recordings, not merely number of adjacent frames.
3. Decode a sample, check duration, frame presentation timestamps, variable frame
   rate, missing/duplicated frames, cuts, slow-motion/time remapping and audio drift.
   Edited playback speed is not true execution speed without a known time mapping.
   Exclude unknown-speed examples from physical tempo ground truth.
4. Apply encoded orientation metadata once. Review 90/180-degree errors and residual
   camera roll; record transformations. Distinguish camera tilt from actual torso
   lean. Never rotate the body upright to remove an observed fault. Keep gravity/
   camera orientation information when needed for posture features.
5. Verify crops retain required feet, joints and relevant context. Review blur,
   compression, lighting, occlusion, multiple people and wrong-person selection.
   Mark unsupported views/low visibility; do not silently label them correct.
6. Verify transcript language, speech timestamps, negation, counts, exercise terms,
   speaker/demonstrator association and lag. Retain original and corrected text,
   uncertainty and reviewer status. Music-only clips need no fabricated transcript.
   Reports must distinguish teaching instructions from observed execution.
7. Audit pose features against sampled frames: joint placement, left/right labels,
   normalization, aspect ratio, confidence, depth reliability and gaps. Fit learned
   normalization on training data only. Do not interpolate long gaps into fake reps.
8. Deduplicate exact and perceptually similar frames/clips; group recuts, derivative
   transcripts, augmentations and shared originals. Split by person/source before
   creating windows. Unknown subject identity is a documented limitation or reason
   for conservative grouping/exclusion, never a claimed person-independent split.

Reviewer-effort update, 31 October: Jose supplied one Marine repetition's phase
times and explicitly declines further manual timestamp annotation. Reuse that
record as a development anchor, infer additional phase proposals from footage and
compatible reference/movement alignment, and request only high-level judgements.
Do not copy the reference's durations into a new execution: preserve the observed
query clock, distinguish posture alignment from speed, and retain cutoff/occlusion
uncertainty. An original and its diagnostic overlay are the same recording, not
independent corroborating samples. Generated/visually inferred timing is not extra
expert ground truth; state which timing accuracy claims remain unmeasured.

Pass data admission with a coverage table, sampled visual review, label agreement
review and reproducible manifest. Quarantine failures with a reason. Cache reusable
features only with the exact preprocessing/model version that produced them.

## Augmentation and training examples

Begin with modest realistic exposure/compression/crop changes and camera-roll
augmentation around +/-5 degrees only where reviewed labels remain valid. Avoid
cutting feet or changing gravity-dependent labels. Apply transforms consistently
through a sequence; no independent frame rotations or flips that invent motion.
Horizontal flips require correct joint-label swapping and fault-label semantics.
Test augmentation benefit on validation data rather than assuming it helps.

Keep true timing for count/tempo supervision. Known time stretching must transform
timestamps and tempo labels consistently; document what simulated examples do not
represent. Preserve long holds, partials, pauses and negative activity. Mask unknown
fault labels rather than treating missing annotations as absent faults. Use still
photos only for appropriate static supervision. Never augment the held-out test
set to select a training configuration.

## Model decision

Primary route: reuse a pretrained pose/motion representation and first establish
a phase-conditioned reference-matching baseline using reviewed acceptable examples.
Test whether its distances preserve posture differences while tolerating supported
camera views and body proportions; do not assume raw 2D angles are view invariant.
Fit any normalization/reference distribution on training groups only. An interpretable
distance baseline precedes a learned one-class/reconstruction model; choose the
learned objective only if the baseline and data justify it. No current checkpoint
is accepted as a squat-technique expert.

Assess posture at comparable phases, but retain original capture time separately
for descent, holds and ascent. Sequence alignment must not erase tempo differences
or use future frames in a claimed live output. A small causal activity/phase model
(initial proposal: one 64-unit GRU) may support segmentation when reviewed phase
labels exist; a multi-label fault head is optional, not required. Persist state
during causal inference and reset on gaps/new sets. Do not share state between
unrelated sequences or independent test subjects.

One bounded comparator: a compact causal temporal convolutional model on the same
features, examples and training budget. Determine context length from pilot rep/
hold durations; start with past-only 2-4 second training windows while checking
whether longer context/state is necessary. No future-frame attention for live claims.

Freeze the pose backbone initially. The current MediaPipe implementation is a
starting candidate, not a production model selection. If visual audit shows it
cannot represent the selected fault, evaluate another pretrained pose backbone or
a compact visual feature branch. Do not add temporal layers to compensate for
invisible/misplaced joints. Check licences, actual checkpoints and deployment
compatibility before adopting an alternative. Different pose backbones require
new compatible features and evaluation, not a silent runtime swap.

Optional large multimodal teacher: offline annotation proposals/review assistance
or distillation. Evaluate its incremental benefit against a visual-only student;
no source tutorial text or answer-bearing report is required at gym inference.

## Initial optimization settings

These defaults apply to the proposed small temporal model, not all model families.
Use a pilot and record deviations before running a larger experiment.

| Setting | Starting policy |
| --- | --- |
| Optimizer | AdamW; weight decay 0.01 |
| New head/temporal-model learning rate | 0.001; bounded pilot alternatives 0.0003 and 0.0001 |
| Pretrained backbone fine-tuning | Only if frozen features prove insufficient; start 0.00001, separate parameter group; limited upper layers first |
| Batch size | 32 sequences if memory allows; record actual batch, sequence length and any gradient accumulation |
| Gradient clipping | Global norm 1.0; monitor clipping and gradient scale |
| Epoch limit | 50 maximum initially, with validation each epoch and optimizer-step/time budgets also recorded |
| LR scheduling | Reduce by factor 0.5 after 3 validation checks without meaningful improvement; minimum LR 0.000001 |
| Early stopping | Stop after 8 unimproved validation checks; require at least 5 completed epochs before routine plateau stopping |
| Improvement threshold | Initially absolute 0.001 on fixed normalized validation loss; verify scale on pilot, then freeze it |
| Checkpoint | Save best validation checkpoint and resumable optimizer/scheduler state; never assume last epoch is best |
| Repeats | One seed for a bounded pilot; repeat the best justified candidate with two additional fixed seeds |

Scheduler and stopping counters must be implemented consistently so LR reduction
has time to be evaluated. Abort immediately for NaN/Inf, broken labels/shapes,
leakage, failed data checks or exceeded compute/spending budget. A tiny-subset
overfit test checks whether optimization works; it is never a generalization result.

Earlier supervised alternative (superseded as the primary route): activity/phase categorical cross-entropy and masked
fault binary cross-entropy, weighted 1:2 after normalization over valid targets.
Inspect per-task losses and gradient behavior; select any balancing change on
validation only. Add event-specific supervision only when reviewed event labels
exist and an ablation justifies it. Record class weighting/sampling; compute weights
from training data alone and evaluate whether rare-fault precision regresses.

Monitor fixed validation loss for scheduling/stopping and independently monitor
all product metrics. If a later checkpoint sacrifices form, tempo or counts, do
not promote it merely because aggregate loss decreased. Establish admissible
metric tradeoffs and acceptance thresholds before selecting a release candidate.
Use a selection-validation split for threshold calibration; never calibrate on
the final test set. Give the final test set an access/evaluation ledger.

## Memorization, underfitting and decision rules

Log train/validation learning curves and per-task metrics, per-person results,
confidence/abstention coverage and rare-fault precision/recall. Compare sampled
nearest-neighbour frames/motion sequences across splits; exact hashes alone do
not establish independence. Evaluate background/view/clothing sensitivity and
video-disjoint/person-disjoint generalization. Repeatedly tuning on one validation
set can overfit that set too; use grouped cross-validation/new validation material
when evidence warrants it, preserving a final untouched test set.

| Observation | Next diagnostic or action |
| --- | --- |
| Training improves, validation worsens | Check leakage/domain imbalance and labels; reduce capacity, regularize or add independent examples; restore earlier checkpoint |
| Both remain poor | First inspect features, targets, gradients and learning rate; increase capacity only after optimization/data checks |
| Erratic loss/gradients | Check corrupt inputs, normalization, LR and clipping before changing architecture |
| Fault missed consistently | Review visibility and labels, then targeted independent examples or suitable visual features |
| Counts fail on holds/partials | Inspect activity/phase/event labels and transition logic; more generic epochs may not help |
| Tempo wrong | Check original timestamps, speed-edited clips and event definitions before model depth |
| Train-like validation good, new sources poor | Treat as generalization failure; broaden people/sources/views and reassess split |
| Larger model adds no useful gain | Keep smaller validated model; remove unused capacity and measure again |
| More data adds no gain | Check label quality, coverage and learning curves; stop indiscriminate collection |

Adding/removing a layer is a hypothesis with a controlled comparison. Change one
major factor at a time when practical. Require benefit beyond run-to-run noise,
report resource cost and retain rollback artefacts. No endless model/hyperparameter
sweep without a new failure analysis and a bounded budget.

## End-of-iteration review and promotion

Review the entire chain: source permissions/coverage, annotation errors/agreement,
orientation/crops/transcripts, split leakage, pose quality, optimization curves,
form/count/set/tempo results, uncertainty and failure clips, runtime/memory/energy,
stale/gap behavior, cue correctness/timing, effort and compute cost. Decide keep,
revise, replace or stop each affected component; write the reason and next action.

Evaluate deployment conversion/quantization against the accepted floating-point
reference on the target runtime. Use streaming replay with capture timestamps,
realistic dropped frames and only past/current information. Complete ordinary
build/contract checks offline. Request scarce phone/glasses time only under the
readiness gate in PRODUCT_REQUIREMENTS.md, or for a clearly blocking diagnostic.

Promote only when integrated form, tempo and rep/set criteria are met with enough
independent evidence and permitted resource tradeoffs. Training completion, low
loss, a high image score or successful API response does not complete this task.

References for implementation semantics: [PyTorch AdamW](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW.html),
[validation-plateau scheduling](https://docs.pytorch.org/docs/stable/generated/torch.optim.lr_scheduler.ReduceLROnPlateau.html),
and [scikit-learn leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html).
The numerical starting settings above are project proposals, not source guarantees.

## Self-generated timing evidence gate — DC-022

Before fitting from inferred cycles, validate actual refined standing time against
report emission time, not merely the report timestamp. Default research evidence
age limit0.75s is a reliability setting, not an approved technique tolerance.
Missing/nonfinite/future endpoints and stale selected subsequences cannot become
accepted complete-cycle supervision. Preserve rejected proposals separately; do
not train on a report only because `fully_bounded_cycle` was true in an old run.
Producer, feedback planner and archive-admission checks all enforce the gate.
Test at least one new real sequence alongside controlled transformations; quiet
synthetic tops failed to reveal the real short-top/merged-interval problem.

## Visual component evidence gate — DC-026

Use one fixed source-space crop across compared frames; retain full-body stability
and separate feet/floor detail. Audit simple visibility grounding before compound
reports. Hidden shoes or floor cannot yield accepted contact/flat-surface claims.
Masked controls do not replace real support-change examples or independently
reviewed useful/unnecessary cue labels. Three selected frames do not establish
continuous contact throughout a repetition. Pretrained visual prose is proposed
supervision, never independent truth for training/evaluation of that same observer.
Preflight dependency disk footprint as well as weight size; log experiment elapsed
time. Keep offline post-set analysis explicit rather than calling it live latency.

## Context and useful wording — DC-027

Do not assert the desired exercise in an observer prompt before examining activity.
Preserve actual non-squat controls and supplied target context separately from
inferred exercise/variation identity. A selected tempo reference is not a universal
right/wrong speed; speak observed estimates and the selected target explicitly.
Validate report schemas/video hashes before batch inference. Distinguish waiting
for a result, tracking loss and insufficient visibility in feedback: an unmeasured
cycle does not justify asking the person to change an already adequate view.

DC028 implementation: join standalone numeric reports to their exact trace hashes,
not a similarly named prior run; keep movement-end and result-availability clocks
distinct. Validate every support frame lies within any displayed excerpt. Check
component-specific source boundaries before vision/TTS: high-confidence pose points
beyond the image do not show visible feet. A necessary in-frame anchor check does
not establish contact. Preserve failed model outputs when a deterministic delivery
guard withholds them; do not relabel guarded outputs as a corrected visual model.


## Mandatory numeric run reporting — user instruction, 2 November 2026

Before each new training run, report 6–10 concise numbered settings to the user
(or send them to the parent for presentation before execution). Show previous
value → proposed value, why it changes or stays fixed, and whether the choice is
an engineering heuristic or supported by measured evidence. Do not launch new
weight updates before that report. These ten groups are the required default:

1. Exact base repository/revision and starting adapter/global step/optimizer state;
   whether weights and Adam moments resume, and their hashes.
2. Dataset version/hash; unique source videos, source groups, temporal windows and
   task examples separately; new/replay counts and selection rationale, omitted
   behaviors and source-family/exposure split. A window is not a video.
3. Microbatch size, gradient accumulation and effective optimizer batch. Frames
   within one video example are not additional training examples.
4. Update budget and actual epochs/passes; shuffle seed, replacement/order policy,
   exact per-example exposure where known. State why this budget was chosen;
   do not call a partial pass two epochs or imply it is an empirical optimum.
5. Optimizer, effective learning rate/schedule, betas, epsilon, bias correction;
   explain configuration changes separately from restoring saved moment tensors.
6. Gradient clipping (none if none), its threshold/type and any measured gradient
   norms. Never invent norms or claim that a positive gradient/update is skipped.
7. LoRA rank, actual residual scale, dropout and adapted layers/modules; frozen
   vision/base modules and precision/quantization. Alpha/r and scale naming vary.
8. Objective, field/token weights and completion masking; activity/phase/subject
   semantics and temporal input sampling (frames/resolution/time metadata).
9. Fixed evaluation sources/rubric and metrics with denominators, including cue
   precision/coverage, old-capability regressions, abstention/context/language;
   keep reused validation distinct from sealed final test.
10. Stopping/promotion criteria, resource/request budgets, checkpoint retention and
    concrete falsifiable hypothesis. A saved checkpoint enables rollback; it does
    not itself prevent forgetting. No automatic increase in updates or branches.

After the run, report actual updates/exposure/time/memory and measured gradients,
paired metrics and raw failure examples, regression analysis and promote/reject
with exact lineage. Keep selected heuristic values distinct from proven optima.
Use the cycle ledger and current handoff; avoid competing planning documents.

At EVERY cycle start, inspect worktree/branch/remote, safely fetch the existing
verified remote, and read the fetched AGENTS.md, this protocol and latest handoff.
If remote instructions changed, reconcile them while preserving dirty work; never
reset or blindly pull over changes. Record the inspected commit. Before finishing,
commit and push scoped code/tests/compact evidence/instructions, exclude secrets,
raw media and weights, and verify remote commit identity. Git history is durable
cycle history. New user instructions override older contradictory notes.

Historical baseline clarification: original step152 used 38 video windows × two
coach/pressure tasks =76 rows, batch1/no accumulation, two epochs =152 updates,
clean pretrained base, rank8/actual scale2, frozen base/vision, Adam constant1e-4,
betas(.9,.999),eps1e-8,bias_correction=False,no gradient clipping, standard
completion-only loss. The expanded continuation used44new+42replay=86rows but kept
152 updates as a matched budget (86+66 rows,66 twice/20 once), not two full epochs.
Replay21windows retained11families with at most2windows/family but omitted both
older holds. Source balance was a heuristic, not behavior-coverage assurance.
Activity weight1→4 and LR1e-4→2e-5 were separate controlled branches, both rejected;
never imply the two changes were combined. See the committed run ledgers.


## No arbitrary project wall-clock cutoff — later user instruction, 2 November

Mac availability is currently six hours; do not impose an arbitrary30/60minute
project stop. Continue useful preparation, evaluation and next-cycle work after a
run finishes. Keep a predeclared optimizer-update budget for causal comparisons;
this is not a limit on the entire project and does not authorize automatic extra
epochs. Each new run still needs the numeric previous→proposed report first.
Future runners must not stop merely because elapsed wall time crosses an invented
threshold. Preserve nonfinite,resource and measured regression protections;
investigate genuinely stalled processes rather than blindly wait or restart.
Do not hotpatch or alter frozen inputs of a healthy in-flight run. If it already
loaded an older elapsed-time guard, record that fact accurately; finish normally
when it is below the guard or resume the latest verified checkpoint if interrupted,
without resetting weights or silently extending the fixed optimizer budget.
This later instruction supersedes historical arbitrary runtime caps in plans.


## Primary observable coaching and pressure-task correction — later user direction

Prioritize trainer-grounded stance/foot positioning,knee bending/movement and
back/trunk posture in the selected squat context. Forward arm extension is usually
secondary for balance in this ordinary unloaded task;source applicability may
change priorities. This is a coaching-content priority,not a universal medical
ranking or injury-risk estimate. Do not infer spinal curvature or3Dknee mechanics
from unsupported projections. Constructive general technique instruction does not
require an observed defect;distinguish it from claiming the person made an error.

Remove synthetic foot-pressure-distribution QUESTION rows from subsequent core
training. They were an auxiliary uncertainty check,not a trainer-derived priority;
50%of original updates and32.2%of latest updates was not empirically justified.
Visible foot position is not measured plantar pressure. Our dataset supplies no
validated calibrated pressure labels. Keep only a small fixed limitation-regression
panel (four existingdevelopmentwindows×two languages=8checks),separate from the
primary movement/cue metrics. Preserve normal visibility/context abstention within
actual coaching examples;do not replace useful coaching with constant disclaimers.

Pressure-driven regression is a hypothesis,not a finding. Controlled A starts152
and removes only the49pressure updates from the completed152update control;the
remaining103coachingupdates keep identical order/exposure/targets and optimization.
Do not resample to152coachupdates,which would add practice and confound the test.
A cannot undo pressure training already inherited in checkpoint152. Keep historical
all-task scores unchanged;prospectively report the SAME coaching-task subset as
primary and the8limitation checks separately. No posthoc promotion of rejected runs.

User requests two variants:A controlled removal,B source-grounded primary-cue
content improvement without pressure tasks. Both independently start the same152
checkpoint. Run their actual MLX jobs sequentially on the16GBshared-memoryMac;
prepareB lightly whileAruns. One run peaked~9GB;no measured evidence supports
concurrent training memory or throughput. No paidGPU without authorization. B is
multifactor content work,not a second pure pressure-causality result. Prereport
its actual frozen data/configuration before launching;report is not another user
approval gate. Continue useful work within the Mac access window without arbitrary
wall-time stops or automatic epoch extensions.


## Latest preprocessing placement — user instruction

Next data preprocessing is onPi;Mac is forMLXtraining/evaluation. ThePiworker
ownssource originals,caption/ASR packets,reviewed section extraction andprepared
versionedtrainingexamples. Trainingworker consumesverifiedpackets anddoesnot
duplicateheavyprocessingonMac. Existingworkingdata mayfinisharunalreadyunderway.
Keepuniversity assistance bounded/text-only throughauthorizedconnection;do not
copycredentialstoPiormakenewservices/securitychanges. If aPiASR/runtimecomponent
isactuallymissing,reportthe exact installedcapability andneededstep ratherthan
claimingunavailabletoolsworkorblockingexistingcaption-basedpreparation.


## Initial output language — latest user scope

Run B uses English-only instructions and supervised responses. Retain Spanish
source narration/transcripts as provenance and admit their useful evidence through
checked faithful English translations; source language is not output language.
Do not duplicate rows into Spanish-output tasks at this stage. Primary evaluation
compares step152 and B on identical English development inputs. Historical bilingual
metrics remain intact and separately reported; dropping a language denominator is
not a model improvement. Earlier Spanish diagnostics remain historical evidence,
not the current promotion gate. Preserve action/bodypart/side/phase/degree and
instruction-versus-observed-error meaning during translation. No B training has
started merely because this scope has been recorded.


## Back-first conditional sequence — latest explicit user direction

Focus the next student trial on source-grounded visible back/trunk/chest posture
maintenance,English only. No knee,foot or arm cue targets in this run. Do not
reinterpret chest-up instruction as a universal vertical torso angle,exact spinal
alignment or an observed error/injury verdict. Normal held squats may receive
maintenance instructions;bad-form examples are not a prerequisite. The five-cue
acquisition proposal and provisional knee-first choice are superseded,not executed.

Use the prepared back-only pilot and source-family-excluded validation. Before
weights,deliver its numeric report. If validation shows a clear paired improvement
without preservation regression,continue the next cycle from the improved stated-
capability checkpoint. If negative or no clear gain,retain the best checkpoint and
try the separate foot-positioning packet next. Do not repeat endless back trials
or LR sweeps. Commit/push each finished cycle;keep source media/weights external.


## Actual-input foot observability and instruction/reference roles

A trainer's setup instruction defines a desired goal;it does not automatically
label the shown stance as an observed positive reference. Keep instruction-only,
demonstrated-reference,context-contrast and visibility-contrast roles explicit.
For future frame-grounded foot preflight,use `validate_foot_evidence` with the
actual decoded `supervised_target`,an input fingerprint and reviews covering the
actual selected frames AFTER any crop. Source packet cues can be overridden by
context and are not necessarily the loss target. Non-null cues on declared
invisible-foot input fail;correct invisible/null examples must remain. Reference
attributes need visible witnesses;the metadata checker does not detect pixels
or guarantee that the student obeys visibility. Never sanitize rawmodel evaluation
with gold reviewlabels. Source professional instruction and assistant pixel review
remain sufficient for development;no new Jose timestamp/expert-review prerequisite.

The completed foot run's sole invisible-viewcase was correctly null-labelled but
the inherited model still hallucinated stance. Future data should isolate foot
visibility from requested intent and wholebody activity using normal framing
contrasts,with source-grouped derivations. This is a bounded grounding diagnostic,
not proof of foot posture correctness or a substitute framing-only product.


## Paired torso pilot protocol — 3 November 2026

The user has now explicitly authorized a new back/torso representation pilot,
superseding the historical back-then-foot sequence as the next action. Pi prepares
synchronized full-body and torso views of the SAME actor and source timestamps;
Mac compares full+full duplicate control against full+torso. Four unique times,
two streams of four 384x192 aspect-preserving frames each give a measured288
merged visual tokens with this installed processor. Neither stream is another
independent example. Preserve shoulders/pelvis and movement context; review both
views for readable answer leakage. No weight updates until actual packet counts,
hashes and numeric settings have reached the parent for user presentation.

Separate visible torso observation from source-grounded affirmative/maintenance
instruction and from an observed defect. Positive examples do not prove defect
detection or spinal anatomy/safety. Measure training-input learning, visual
conditioning and family-separated development performance separately. Proposed
Healthfx/AthleticExpression/Scott holdouts remain officially training-pool sources,
locally excluded from fitting; no change to the70/6exposed/9validation/15sealed
allocation. Do not treat publisher groups as verified unique people.

Both arms must restore identical step152 adapter and Adam hashes, seed, sample
order, per-row exposure, English prompt/targets, completion mask and optimizer.
Keep actual postprocessor token counts, per-unit raw observation/cue outputs and
the exact six previously correct old-development cases. Aggregate6/8 alone may
hide swapped wins/losses. Preserve both previously correct standing/no-cue cases.
Use native original_instruction_windows/rawASR for spoken support, explicit
source-frame timestamps for visual alignment. Duplicated control changes the
comparison from single-video packaging; scale/background/padding differences in
the ROI remain confounds, not proof of anatomical understanding.

The small-fit check uses the same declared training examples, not an extra hidden
pretraining stage. Track a fixed clear subset at exposure checkpoints; report fit
as fit. Freeze held-out rubric before generation and use holdout baseline/terminal
only. A separate neutral observation prompt may measure torso visibility and gross
visible motion, not precise spinal curvature. Do not feed gold observations to the
deployed student or use gold reviews to sanitize its raw generated outputs.
