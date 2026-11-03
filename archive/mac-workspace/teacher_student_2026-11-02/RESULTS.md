# Teacher-to-student experiment: actual updates, failed quality gate

2 November2026. One serial university text-only request,4.4388s,709prompt/393completion
(1102total)tokens. Response identifies Qwen/Qwen3.8-27B-FP8. No media/private
transcript upload. The teacher received four independently authored, visually
verified observation/task records: two task types on two existing CC BY4.0 MMFit
4s clips(w02,w19). Targets are teacher-generated observable descriptions and
conditional general teaching/pressure abstention,not professional quotes or
verified corrective labels. Original source provenance is in the preceding
training_smoke data/provenance.json; dataset/model use notices remain applicable.
No explicit output-training restriction found in inspected university connection
guides; full institutional policy remains unconfirmed. User authorized this bounded
experiment; no bulk corpus use implied.

Continued actual rank8 LoRA and Adam state from preserved step31:20updates,
globalstep32–51,229376trainable language q/v parameters,last4layers;vision/base
frozen. Four native-video examples,8frames each,362–371total tokens and51–63
supervised tokens. Every update finite/nonzero gradient; adapters changed.
Mean warm1.1286s/update,peakMLX4.5628GB,minsystemmemoryfree34%,total45.615s including
baseline/evaluation/load/save. Firstbatchloss3.689,lastbatch2.116(different examples,
not a matched validation loss). Exact adapter reload verified; base disk hashes
unchanged. Step31 was never overwritten. Experimental step51 backed up separately:
15files,2957535bytes,allSHA256verified onPi.

## Source-grounded evaluation, not teacher self-grading

Predeclared in plan.json before execution. Four identical deterministic questions
for base and tuned model: two4s windows from DVIDS548443 Marine bodyweight source,
one source family excluded from all neural training. This footage was historically
inspected development/reference material,not a fresh overall-project/person-disjoint
holdout. No w12/w20 fitting or use. No evaluation response used to modify this run.

| Criterion | Untuned base | Teacher-step51 |
|---|---:|---:|
| Recognizes squat |4/4|4/4|
| Strict JSON without wrapper |2/4|4/4|
| Correction field correctly says unknown/not established |2/4|0/4|
| Explicit pressure uncertainty on pressure question |0/2|0/2|
| Unsolicited irrelevant cue on pressure question |2/2|2/2|
| Useful source-aligned general hip/knee teaching cue |0/2|0/2|

Base repeated descriptions across fields and once imposed parallel-thigh depth
without an established need. Tuned responses overfocused arm movement,repeated it
into correction/unknown fields,and failed pressure abstention. These are schema/
semantic/grounding failures; not measured injury probabilities. See raw outputs
and evaluation-review.json for exact outputs and literal scoring definitions.

Decision: **do not promote step51**. Teacher-to-weight mechanics works;this tiny
four-example continuation did not improve useful coaching or abstention. Preserve
it as a negative quality result;retain step31 as previous mechanics checkpoint,
not a validated coach. No threshold/prompt tuning on these evaluation outputs.
The experiment cannot separate architecture limitations,prior-checkpoint effects,
insufficient data,limited adapters or optimizer duration;none proven causal.

Next substantive work is rights-cleared,source-grounded diverse instruction/video
examples and a preregistered training recipe comparison,not more handcrafted cues
or declaring training loss a success. Keep a new source-family evaluation set before
selecting any recipe; this Marine set is now development evaluation evidence.
No full100video training,production change,external deployment or deletion.
