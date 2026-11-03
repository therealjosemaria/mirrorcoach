# Paired torso pilot — completed, both candidates rejected

Closer torso input did **not** improve the matched full-body control. Keep the
step152 development incumbent. This was real fine-tuning:48Adam updates per arm,
independent step152+moment restores,same six rows/order/eight exposures. Both
reach global200;they are separate branches,not consecutive200→248training.

## Paired outcomes

| Measure | Step152 baseline,each packaging | Full+full control | Full+torso |
| --- | --- | --- | --- |
| Supported positive cue coverage |0/4|3/4|3/4|
| Source/context-supported emitted cue precision |0/2|3/6|3/6|
| Null-context cue abstention |2/2|0/2|0/2|
| Development activity correct |6/6|6/6|5/6|
| Complete development responses |2/6|3/6|3/6|
| Old activity retention |6/8|5/8|5/8|
| Same six previously correct cases preserved |6/6|5/6|5/6|
| Old standing/no-cue preserved |2/2|2/2|2/2|

Six development sections are three source/publisher families;Healthfx contributes
three sections,not three independent people. All remain official training_pool,
locally excluded from fitting. Final15sources were not processed.

Both emit **“Keep your chest up.” on all six terminal development inputs**. This
matches three positive criteria but substitutes chest instruction for Athletic
Expression's back criterion and speaks during ordinary standing and incomplete
pelvis context. It is not proof of a clinically wrong chest instruction;it fails
the frozen source-specific criterion/applicability objective. A constant-cue
baseline would also cover3/4positive criteria and abstain on0/2null cases. Thus
3/4coverage alone is not meaningful evidence of visual posture understanding.

Paired additionally labels Scott's standing/outro as hold. Both lose the SAME old
paused-bodyweight case,zawXRtyOTuA-2-6:squat→insufficient_view. No swapped win hides
this regression. Both reached the ceiling at the same check where preservation
failed,so exposure is genuinely matched;no extra training to compensate.

## What learned and what did not

Fit complete responses at6/12/24/48updates:
control0/6,0/6,3/6,3/6;paired0/6,0/6,2/6,3/6. Both finally learn chest wording for
Wodstar/Marine and explicitly requested Washington standing setup. Neither learns
Emily's held-torso-specific instruction,ordinary-standing abstention or even the
easy no-person-animation negative. No rounded-back/extension or necessary-correction
truth exists in this packet;positive maintenance learning remains the objective.

In four synthetic same-prompt video substitutions,coarse activity tracks displayed
pixels4/4 in each arm,but the cue remains chest-up4/4. This supports preserved
coarse visual response with failed cue applicability,NOT a completely broken
vision encoder. Two swapped null contexts still get cues.

The separate neutral observation probe reports all four clearly moving sampled
squat sections as held in each arm0/4moving classifications. Actual sampled frames
were inspected:each includes visible changes in body level/joint configuration.
Standing answers awkwardly deny all offered categories. Scott's outro has partial
upper pelvic/waist visibility but incomplete lower pelvis/legs;the model's broad
“pelvis visible” claim is therefore ambiguous,not a calibrated anatomical result.
No precise torso/spinal observation accuracy can be measured from these labels.
These six neutral outputs are raw,not postprocessed with gold annotations.

## Mechanics, compute and reproducibility

- Packet52f921e03b8b38a90efd04c1de39e089d83738d6dc5237fd179fca411108b619;
  12sections/7videos/7publisherfamilies;fit6/4families,dev6/3families.
- Actual96JPEGhashes decoded/verified;two384x192streams×four times. Both arms'
  12rendered prefix hashes,source times,target masks/token counts match exactly:
  288visualtokens per input. Four unique instants count as one section,not8samples.
- Timestamp metadata uses explicit microsecond ticks relative to first sourcePTS,
  solely to render group times with the installed processor;1MHz is NOT sourceFPS.
  Original native frame indices/sourcePTS remain in packet-compact.json.
- Optimizer78.865s control,76.993s paired;total job403.695s(6m43.7s),including
  baseline/evaluation/checks/reloads. PeakMLX5.136GB each,not end-to-endRAM/RSS.
- GradientL2 control0.853–5.941(mean2.881),paired0.805–5.987(mean2.870).
  All finite/nonzero;no clipping. Actual raw48step traces retained.
- Both change16adapter tensors;frozenbase hashes unchanged;terminal adapter reload
  exactly matches saved arrays. Step152 adapter/Adam hashes remain unchanged.
- No university requests,new installs,source/video uploads,media deletion or
  production/live changes. Full repo346tests+4subtests pass(one preexistingpytest
  configwarning). Engineering counts are not coaching accuracy.

Run declaration records all settings;packet-compact.json preserves source/native
ASR-versus-visual spans,ROI transforms/frame hashes and role allocations. Raw per-
unit outputs,observation probes,swaps,retention and checkpoints' metadata are here;
full weights/images stay external in the taskworkspace/Pi source archive. No
additional full rejected checkpoint backups were made. They were not deleted.

Reproduction with existing env/assets,without new dependencies:

```sh
MIRRORPT_WORKSPACE=/absolute/task-workspace \
MIRRORPT_PAIRED_PACKET_DIR=/absolute/checked-packet-directory \
  /tmp/mirrorpt-vision-venv/bin/python scripts/training/run_paired_torso_pilot.py
```

Runner refuses an existing experiment-run directory;do not overwrite this run.
Historical Pi-only recipes are in scripts/acquisition/*back_dual_view*v1.py and
add_back_dual_view_contexts_v1.py. They are provenance,not imported on Mac or newly
executed. Exact executed runner/helper hashes are in runner-provenance.json.

## Decision and next bounded question

**Reject both global200 branches. Retain step152.** No automatic epochs,crop
variants,feet fallback or new weight updates follow this completed experiment.

The test rejected “adding a closer torso view alone solves the bottleneck.” It did
not test a larger diverse corpus,new backbone or distinct positive posture
patterns. Main evidence is task conditioning failure:activity reacts to the
video,but learned cue wording is nearly input-independent and spills into null
contexts,while one older activity is forgotten. Hypotheses about LoRA capacity,
quantization or frozen vision remain unproven.

Highest-impact next experiment should first learn/test back-cue APPLICABILITY
from clearly visible normal execution,standing and genuinely incomplete-human
views,with explicit observation labels and targeted retention examples. Separate
that learning check from free-form wording,so a majority chest-up answer cannot
pass. This needs a new numeric pre-run report and frozen criteria;it is a proposed
objective/data intervention,not something executed here. No new human timestamp
annotation or catalogue of bad form is required. Avoid another blind LR/epoch
sweep or additional zoom variants without evidence.


### Follow-up qualification

Read POSTMORTEM.md:the neutral moving→held probe uses an untrained free-sentence
interface;all4moving cases are correctunder the trainedJSONinterface. It is prompt
sensitivity,not established general temporal inability. Both nullFITrowsalsofail
after48updates. Chestthemeis50%ofalltargets/75%ofnonnull,not a strictall-row
majority. Tokenallocation is measured;per-fieldlosscausation is NOT. No newmodel
calls/training inthisfollow-up.
