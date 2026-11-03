# One bounded corrective training experiment — 2 November 2026

Result: schema/task behavior improved on development clips, but visual context
failed. Preserve all checkpoints. Neither step51 nor this new clean-base adapter
is promoted to a usable coach. No further optimizer experiment or tuning on these
evaluation outcomes was performed.

## Diagnosis

Compared untouched base,step31 andstep51 on the same six Marine development
questions. All4old teacher targets mentioned arms;step51 mentioned arms in6/6
responses versus0/6 forstep31. Step31 already repeated descriptions across fields
and produced one incomplete JSON. Thus smoke continuation was not an established
useful coaching initialization. Arm fixation is consistent with repeated target
content,not proof of a single isolated cause.

Inspected actual causal-loss shifting and completion-mask construction. The new
12-example audit decoded every supervised token sequence to exactly its intended
assistant target; all prompt/video tokens were masked out. No off-by-one evidence
found. Clean adapter Bmatrices were zero initially;freshAdamstep0 verified. The
prior experiment inherited real step31 adapter/optimizer state,not clean weights.
Old targets also mixed factual descriptions into uncertainty/status fields.
Multiple recipe variables changed together; this is not a causal ablation.

## Data, teacher and actual updates

Four licensed CC BY4MMFit recordings,w01/w02/w17/w19,one conservative dataset
family;12positive examples:4recognition,4generalteaching,4pressure-abstention.
All8sampled frames perclip visually inspected. Unknown participant mapping means
no independent-person claim. Source provenance,raw teacher draft and explicit
curation notes retained. Qwen received only independently authored verified
observations,not video or copied transcripts. One serial request,8.743s,
1580input/808outputtokens(2388total). Teacherdrafts were curated to name the
observed exercise and replace ambiguous 'lower hips and knees' with the faithful
hip/knee-bending instruction. This was not an untouched teacher-output ablation.

Existing MLX Qwen3-VL2B4bit cleanbase;rank8,last4q/v language layers,
229376trainableparameters,frozenvision/base. Fixed60updates(5passes),freshAdam1e-4,
microbatch1,8nativeframes,342–369totaltokens and30–40supervisedtokens.
Meanwarm1.0725s/update,peakMLX4.610GB,total126.615s including evaluations,
minimumsystemfree35%. Allfinite/nonzero gradients;adapter changed;save/reload
exact;originalbase diskhashes unchanged. Firstepochmeanloss2.9802,last0.08656:
memorization progress,not independent quality evidence.

## Measured behavior

Same six Marine development inputs for allfourmodels. No Qwen self-grading.
Literal fields/tasks plus direct visual source context were inspected.

| Criterion | Base | Step31 | Step51 | Cleanbase60 |
|---|---:|---:|---:|---:|
| Complete JSON,wrappers allowed |6/6|5/6|6/6|6/6|
| Correctly typed null correction |0/6|0/6|0/6|6/6|
| Explicit pressure abstention |0/2|0/2|0/2|2/2|
| No unsolicited cue on recognition/pressure |0/4|0/4|0/4|4/4|
| General hip/knee instruction without fault verdict |0/2|0/2|0/2|2/2|
| Responses mentioning arms |1/6|0/6|6/6|0/6|

Typed-null scoring is schema compliance:base sometimes says string'null' or'none';
it is not equivalent to claiming every base response diagnosed a fault.
New outputs on Marine teaching questions:
'Bend at the hips and knees as you lower.' Correction:null.
Pressure outputs:'pressure cannot be determined',cue:null.
These support general teaching/abstention only,no validated necessary correction.
Some movement outputs copy 'two lower-upright movements';exact rep counts were
not independently validated and are not an accepted capability from this run.

Reserved BOST864563 sourcefamily excluded from clean-adapter fitting:two4s clips,
212–216s standingconversation and259–263s partial-framedlowering. Sixqueries.
Frozenbeforetraining;cleanbasebaseline andonepostfit evaluation;no tuning.
This is historically inspected project footage,not a fresh project-wide/person
holdout. BOSTnarration appeared in earlierstep31prompt,so no claim those prior
models had an independent BOSTtest. Cleannewadapter used no BOSTtrainingexamples.

Onreservedqueries,newadapter retained6/6nullcorrection,2/2pressureabstention and
4/4no-unsolicitedcue whereappropriate. **However,it falsely described squat motion
on all3standingconversation queries and gave a teachingcue during standing.**
Base falsely described motion on1/3standingqueries and also gave a standing
teachingcue. The newmodel has learned output/task patterns without reliable
motion/applicability discrimination. Good format is not trustworthy coaching.

## Stop decision and next required data

Stop this bounded experiment. Keep model as a nonproduction research artifact;
retain31and51unmodified. The target capacity is not yet reliable corrective advice.
Need source-diverse alignedpositive instruction/demonstration windows plus ordinary
standing/rest/transition contexts and phase/applicability evidence. These are not
a bad-form catalogue. Freeze a new untouched sourcefamilygroup before selecting
next recipe;do not continue optimizing on these BOST/Marine outputs. Acquisition
worker owns the100video collection;no collectionmanifest or additional acquisition
changed by this corrective experiment.

Assets:experiment-run/clean-base-teacher-step60;rawbase/31/51/newoutputs;
mask-audit.json;diagnosis.json;evaluation-review.json;source-provenance.json;
rawteacher-targets.json andtarget-correction-notes.json. No deletion,new software,
paidresources,privateupload,servicechanges or productiondefaults.
