# Learning-dynamics probe: task fit and opposing-video swaps

Frozen step152 and unweighted304 only:16 supervised forward passes,16 generations,
zero optimizer updates,48.84seconds,peak3.318GB. Existing development/training
sources only; sealed final families untouched. Eight actual training examples were
selected before results:four new (standing,explicit setup,short squat,long squat)
and four replay (English/Spanish squat and standing). Exact actual prompts,
targets,sampling and semantic-value token losses were used.

| Four-example mean |152|304|
|---|---:|---:|
|New completion NLL|0.8913|0.5836|
|New activity-value NLL|0.4132|0.6931|
|New cue-value NLL|2.0913|1.4841|
|Replay completion NLL|0.0994|0.1252|
|Replay activity-value NLL|0.3830|0.4565|
|Replay cue-value NLL|0.2117|0.3232|

The new language target fits better on average while activity fit and replay slip
on this tiny panel; completion loss alone hides the relevant deterioration. This
supports testing over-adaptation, not a uniquely proven cause. Labels/semantics,
active-frame coverage and the small panel remain limitations. Decoder emitted an
H264 mmco warning on existing source data; complete frame counts were returned,
but this is not a claim that all source decode artifacts are ruled out.

Opposing-video swaps keep the prompt identical within each pair/template. On the
mqYI2gZwHdg training family,304 distinguishes standing from squat under BOTH old
and new templates. On the OVR development family,304 says standing for BOTH videos
under BOTH templates;152 distinguishes them under both. Thus304 is not wholly
video-invariant; changing template alone does not recover this development pair.
The152 training moving/new-template response has malformed JSON and must not count
as valid accuracy merely because its text includes squat. Raw outputs retained.
Video differences include scene details as well as motion; not a controlled proof
of which visual features are used. New assessment template explicitly requests
activity/abstention, so this is an applicability-aware probe,not a pure lexical
substitution experiment. No new final-test claims.

Cached old-development breakdown (32responses,8windows,3families):squat recognition
15/16→3/16,standing8/8→8/8,transition0/4→0/4,visibility-loss0/4→0/4.
Coach12/16→6/16;pressure11/16→5/16. Regression spans tasks/languages rather than
only one new prompt. Per-source results and exact exposure stored separately.
Actual continuation exposure was76new+76replay updates:squat78,standing52,
transition10,insufficient_view10,hold2. Only one distinct hold example; class count
alone does not support a majority-standing explanation. Replay21 of38 old windows
limits preservation; this is a potential confound,not experimentally isolated here.

Next bounded experiment:restore152+Adam exactly,change ONLY constant LR1e-4→2e-5,
keep86examples/order/seed/prompts/frames/rank/standardloss. At40/80/120 updates,
monitor frozen old-development32responses;stop on two consecutive >=4netactivity
loss checks. Require preservation of23/32oldactivity and28/40Schoolactivity plus
new supported-cue coverage improvement without worse standing/pressure or
unsupported-cue behavior. This is the third and final branch this cycle,not a
request for an epoch sweep. See lower_lr_training_2026-11-03/preregister.json.
