# Run B v1 — completed and rejected

Decision: **do not promote step206**. Keep step152 as the narrow development
incumbent,not a validated live coach. A and B were independent continuations of152.
No sealed-final source was opened,no university calls or new source preprocessing
were performed by the training worker. No process remains active.

## Reported versus executed

The parent confirmed delivery of the ten-setting report at16:53UTC before training.
Verified packet SHA7cf419142702e735cd0be2c5725f89f9a37b95c364b9bf2d442fa7fe15b0a2e5.
Five Pi-reviewed units/40exact frames/five clips(5,916,377bytes),three source families;
combined with22old coaching replay rows:27ranges,12videos/families. Only one family
is additional to replay. Emily's setup range overlaps old standing footage but
has explicit setup intent,not an independent recording. This is not70video fitting.

English-only prompts/targets;8replay rows translated,including2non-null cues with
the same faithful translation. Two complete seeded shuffles,each row exactlytwice:
54updates from152→206,10new-target updates and44replay. Batch1,accumulation1;
Adam2e-5,constant,betas.9/.999,eps1e-8,biascorrectionFalse,no clipping;exact152moments.
LoRArank8,alpha16,actualscale2,q/v layers24–27,dropout0,229376trainableparameters;
base/vision frozen. Unweighted completion-only loss,no pressure training.

Eight exact Pi-reviewed frames per new range,not16unreviewed frames and not the
first4seconds. Original8frame replay unchanged. The Qwen processor renders four
paired-frame timestamp groups using actual timing gaps at measured source FPS.
The initial launch stopped before any optimizer update because requested range
starts need not lie on the source frame grid. The corrected implementation uses
the first actual selected frame as time origin,with recorded source origin and
integer frame indices(max2ms codec rounding error). Same frames/data/settings;
failed preflight retained. This was an integration error,not training regression.

## Paired English results — unchanged inputs and historical scoring

| Measure | Step152 | B206 |
|---|---:|---:|
| Old development activity |6/8|6/8|
| School monitoring activity |7/10|7/10|
| Old standing/no-cue preservation |2/2|2/2|
| Old supported-cue precision |1/4emitted|1/6emitted|
| School supported-cue precision |1/3emitted|2/5emitted|
| School eligible cue coverage |1/2|2/2|
| Unwanted low-pose School cues |2/2|2/2|
| Existing new-development JSON validity |1/3|3/3|
| Existing new-development activity |1/3|2/3|
| Exact newly taught topic on training units |0/5|0/5|

School monitoring is repeatedly exposed validation,not a new test. Its two low-pose
no-cue windows contain small movement/partial rise;original labels are retained,
not portrayed as clean clinically reviewed holds. Coverage gain is real on this
small panel,but precision40%fails the50%gate,and unwanted low-pose cues fail≤1/2.
Old assessment clips28–32and32–36 acquire inappropriate generic lowering advice.
School136–140also acquires a standing/setup instruction under the movement-only
prompt. Standing2/2is specifically the old development subset,not all setup frames.

New-development candidate emits a necessary-correction claim in1/3responses and
an unsupported thigh-parallel target in another. One cue text is a faithful broad
lowering instruction,but its activity is wronglystanding. Therefore zero of the
three responses jointly satisfy activity+source-grounded cue+nullcorrection.
Do not describe schema-valid3/3as useful coaching3/3.

Historical bilingual scores remain unchanged. Removing Spanish tasks/denominators
is a scope change,not a measured model gain. The secondary English nonobservable-
pressure panel passes4/4without further pressure training;it is not the core goal.

## Raw examples and what failed to learn

- New stance setup:instead of supplied comfortable width/toe-angle instruction,
  B says `hold the front leg at the 3 o'clock position and the back leg at the
  9 o'clock position.` This is invented and unsupported.
- New knee tracking and chest maintenance:both collapse to the old generic
  `Bend at the hips and knees as you lower.` The knee example also becomes standing.
- Marine chest/flat-foot instruction:also collapses to generic lowering.
- Bottom-hold maintenance:malformed JSON plus an unsupported seated/legs-extended
  description,instead of maintaining the demonstrated torso position.
- New-development kLm:the same general lowering instruction appears in bothcue
  andcorrection fields,although no necessary correction is established.

These are assistant source-grounded semantic audits,not independent clinical
judgments. General affirmative instruction is allowed;the rejection is not because
positive demonstrations lack mistakes. The new source-backed themes were not
learned reliably even on their own training inputs.

## Measured computation and interpretation

54finite-gradient updates completed. Optimizer78.56seconds,total158.24seconds;
peak MLX5,240,026,475bytes. Gradient L2 min/median/max.273/1.434/6.104.
Checkpoint reload exact;base and step152adapter unchanged. Adapter206 SHA
f82df17fb8fb63de1be81449d5dc42562f8f55d7b2f924c79cb478c34f56dd39;
Adam SHA5e2d1a95e37cd100751cd5641339e33081639771dafc156c2dfee88d5a0cf76a.

The five new rows received only two exposures each. Their mean loss1.048remains
above replay.132;each new row's second exposure loss declines,but correct target
generation is0/5. This supports incomplete acquisition of new targets in this
specific run,not proof a higher learning rate or more epochs would generalize.
Do not repeat blind LR/template/epoch sweeps or infer broken vision from this.

Next useful dataset intervention is the actually aligned expansion with distinct
source-grounded stance/knee/trunk examples and applicable maintenance/setup versus
movement contexts. Predeclare topic exposure and retained-capability checks before
another run. Do not confuse70transcripts with70aligned training videos. The Pi
worker owns that preparation;keep its next packet out of this frozen experiment.

## Reproduction and retained artifacts

Run `score.py` to regenerate the unchanged deterministic English metrics from
stored paired responses;semantic-audit.json records criterion decisions separately.
plan.json,input hashes,exact order,target/mask audit,frame/time metadata and raw
outputs preserve this run. Media/weights/optimizer tensors are external,not Git.
The local candidate is retained as the temporary rejected diagnostic checkpoint;
no permanent deletion or redundant rejected-checkpoint backup was performed.
Restore external media and base/incumbent from the existing Pi artifact authority,
using source/section/frame hashes. run.py uses the prior committed A runner only
for identical legacy new-development sampling/prompt definitions;no Aweights load.
