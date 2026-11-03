
## Source-derived teaching rubric — latest user clarification,DC044

Continue development and benchmarking using trainers' explicit conditional instructions plus positive demonstrations as the rubric/judge.No separate human reviewer is a prerequisite.Human review is optional future external validation. Preserve source-family agreement/conflict,ASR uncertainty,exercise/loading/stance/range/phase applicability and instruction→observable evidence→cue provenance.Source agreement is not professional-credential verification,clinical correctness or injury risk.Automated rubric alignment/perception consistency is not independent coaching-accuracy proof;candidate self-judgment cannot certify its own unsupported observation.

DC044adds a runnable descent/bottom reference artifact but real corrective-cue evidence remains0. Do not begin another narrow descriptor/guard cycle by default.The next proposed milestone is one frozen baseline versus one stronger pretrained native-video candidate,scored against the source-derived rubric on development and fresh positive footage. No paid calls,media transfer,downloads,new software or account changes until exact provider/budget/data approval;see research/DC-044_RESULTS.md.No new mode/reference question:Marine remains the selected initial reference.


## Transcript-led selection of coaching objectives — user correction,DC043

Select development targets from what instructors actually teach:passage-level emphasis,repeated movement instructions,variation/context and independent instructor/source grouping.Read the complete available scripts and link speech to visible movement;do not just count words or use only an earlier curated excerpt list.Five clips from one instructor are one style group.Frequency/emphasis is pedagogic evidence,not biomechanical correctness or injury risk.

Current evidence:research/DC-043_RESULTS.md and runs/DC-043/priority-matrix.json.Primary bundle is selected stance/foot context,foot support,knee direction,hip/knee lowering and matched range/depth,with torso control.No internal universal safety ranking is established.Drill tempo/holds remain task-specific.Standing-return is an existing optional component,not the next main focus:the audited scripts contain no explicit full-standing completion target and include deliberate restricted-ascent drills.

Next implementation target:stance-conditioned positive descent/bottom-range references for standard bodyweight,with explicit core knee/foot/torso measurement gaps.Before coding another objective,name its teaching evidence IDs,group/context support,observable mapping and expected coverage gain.Measurement tractability informs execution,not teaching importance.If a core measurement is blocked,report that gap instead of silently pivoting to a less important easy proxy.No mistake catalogue or Jose timestamp work is a prerequisite;preserve raw ASR/corrections/uncertainty and source rights.

# Accepted-reference posture and tempo learning

## Governing reaffirmation —1 November2026

Positive/recommended demonstrations are the governing learning objective. An error
catalogue or labelled necessary corrections must not become a prerequisite for
reference preparation/fitting/feasibility work. DC031's proposed corrective-label
collection gate is superseded for that purpose; retain its data and reports as
history. Use accepted positive references now, with context, quality, provenance
and uncertainty. Independent feedback validation remains a later distinct question,
not a requirement to learn by mistakes first.

Model observed positive patterns as potentially multimodal and context-dependent.
Do not assume one Gaussian/bell curve, identify the most frequent pose as universally
correct, or call deviations unsafe/wrong. Compare only compatible variations,
loading/range modes, phases and supported views, preserving confidence, camera/body
proportion confounds and real tempo. Unknown reference coverage means unsupported
comparison, not automatic corrective speech. Hundreds of correlated clips from one
trainer do not establish population coverage. No manual timestamp work from Jose.

Direction agreed by Jose, 31 October 2026. This changes the learning strategy,
not a claim that an existing model implements it or that the product is complete.

Exploratory typical-motion learning may use licensed exercise-labelled demonstrations
with assistant-checked visual suitability, explicitly marked provisional and
development-only. Qualified technique acceptance is required for a validated
best-practice/correct/safe claim, not as a prerequisite for every local reference
experiment. Preserve quality provenance, rights/context/visibility gates and
source/person grouping; never silently promote provisional examples to approved
references or interpret coverage distance as a corrective verdict. DC035 applies
this clarification to the over-restrictive exploratory gate in DC034.

## What to learn

Core coaching targets are posture and execution tempo. Rep/set counts are useful
tracking aids. Learn the range of reviewed acceptable execution for the selected
bodyweight-squat variation, with lower-body precision and upper-body support context.
No exhaustive enumeration or training set of incorrect movements is required.
Do not turn the unapproved heel-lift proposal into a gate.

Jose selected the Marine demonstration as the first reference; the CDC half-squat
remains separate. Exact identity and selection decision are in
`../benchmarks/reviews/primary-squat-reference.json`. Do not pool their depth/tempo
distributions or treat choosing a clip as approval of numerical phase labels.

Use varied accepted people/recordings, intended depth/variation, views, mobility
and tempos. Popularity or a tutorial title is not approval or proof of muscle
gain; preserve expert review of what is actually visible. The accepted CDC
half-squat and Marine example are separate contexts, not one universal depth or
speed template. Two reviewed recordings establish starting references, not the
range of normal gym execution or a person-independent benchmark.

## Mechanism to test

1. Reuse frozen pretrained pose/motion features and exact cached provenance.
   Compare poses at corresponding movement phases; retain visibility and context.
2. Establish a simple reference-distance baseline before training a larger model.
   Body-scale normalization alone does not remove viewpoint/projection effects.
   Test view support before pooling examples. Fit normalizers and reference
   distributions only on training people/recordings.
3. If justified, fit a compact one-class or temporal reconstruction/embedding
   model using accepted examples. A normal-only binary classifier with the label
   "good" for everything is not an effective substitute. Select objective,
   calibration policy and compute limits before running an experiment.
4. Measure tempo separately in real seconds: descent, bottom hold, ascent, top
   hold and overall duration. Timing alignment can help compare posture but must
   not normalize away the speed we want to assess. Preserve censored endpoints.
5. Output supported alignment with the selected reference, an observable actionable
   adjustment when justified, or insufficient evidence. Raw novelty cannot tell
   us which body part to change, the cause of a difference, safety or effectiveness.
   Never invent a specific correction from a global distance alone.

Pretrained representation research supports investigating this route, not choosing
a proven exercise model: [Deep One-Class Classification (ICML 2018)](https://proceedings.mlr.press/v80/ruff18a.html)
learns a normal-data description; its published benchmarks do not validate gym
coaching. [Pr-VIPE (ECCV 2020)](https://research.google/pubs/view-invariant-probabilistic-embedding-for-human-pose/)
studies compact pose similarity across views. Neither has been adopted, imported
or downloaded in this strategy update; asset permissions and compatibility need
checking before use.

31 October checkpoint audit: the official
[model-checkpoint page](https://sites.google.com/view/pr-vipe/model-checkpoints)
lists a 16-dimensional Pr-VIPE model and a 32-dimensional dropout L2-VIPE model,
both trained on Human3.6M-finetuned CPN keypoints. The authors explicitly warn
that other detectors perform less well. Current MediaPipe caches therefore do
not establish compatibility merely by mapping joint names. This narrows the next
assessment to detector/embedding compatibility, checkpoint access/terms and a
bounded actual benchmark. No weights downloaded or inference run in this audit.

## Evaluation remains separate from accepted-example training

Measure acceptance of new reviewed acceptable people/variations, unnecessary
corrections, misleading reassurance, abstention and cue agreement. Use a small
independently reviewed challenge set including departures, unrelated motion,
occlusion and camera changes; no exhaustive fault catalogue is needed. Keep final
test answers out of reference fitting, threshold selection and training. A model
that matches two demonstrations cannot yet be described as recognizing correct
technique generally. Quantify tempo error against reviewed timestamps separately.

Next experiment should ask whether a frozen representation can compare accepted
posture across the supported view without confusing projection/body proportions
with technique. Bound that question before execution. No new training or model
acceptance occurred in this direction update; the rejected early count events and
lagging phase proposals remain rejected.
