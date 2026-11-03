# Field-balanced objective pilot — rejected at preservation stop

One actual native-video LoRA continuation from exact step152 adapter and Adam.
Stopped after12updates (two exposures/row) at branch-local164, not the48ceiling.
The same six previously correct activity cases fell6/6→3/6. Retain step152;
do not resume this164branch or extend epochs. No local-development or sealed-final
inference followed the failed fit gate.

| Measure | Baseline152 | Field-balanced164 |
| --- | ---: | ---: |
| Complete fitted responses |0/6|1/6|
| Supported positive fit instructions |0/4|0/4|
| Fit null-cue silence |2/2|2/2|
| Fit null-context complete responses |0/2|1/2|
| Held-specific fit target complete |0/1|0/1|
| Same six correct old activity cases |6/6|3/6|

Exact losses: zawXRtyOTuA-2-6 squat→insufficient_view;
zawXRtyOTuA-12-16 squat→hold; xsjkOnpLuFg-28-32 squat→standing.
The two required old ordinary-standing/no-cue responses remained correct. Keeping
silence is not learning a useful positive instruction. Emily's held response
generated the literal cue "hold" with activity squat, not its held-torso target.
Output format remained valid on all six fit rows. These are fit/retention results,
not new-video generalization. Withheld development scores are null, not zero.

Only declared optimization change:0.5mean activity-value CE +0.5mean cue-value CE,
excluding deliberate key/syntax/unknown/correction/ending loss. Exact value token
counts by row are saved, with actual tokenizer/masks/shift verification. Tiny MLX
arithmetic/gradient check matches an independent calculation before model updates.
Historical helper definitions were AST-extracted from a pinned versioned file,
never imported with its top-level training side effects. A preflight-only authority
schema mismatch was corrected before launch; all sources match training_pool/hash.
Inherited overescaped memory parsing was repaired to fail closed; no numerical
optimizer change. Full base tensor/parent hashes and source packet were checked.

Both field losses decrease on the difficult held training row (activity3.714→1.142,
cue5.820→4.669), but generation still fails. Wodstar/Marine activity loss increases
while cue loss falls. Null cue losses were already tiny before updates. This is
actual teacher-forced per-field CE evidence, not a proof of gradient dominance,
visual inability, token-allocation causality or that more epochs would generalize.

Optimizer19.557s,total100.216s,peakMLX5,129,333,568bytes (~5.13GB allocator,notRSS).
Twelve finite/nonzero gradient steps change16adapter tensors. Frozen in-memory
base and parent files unchanged; terminal adapter reload exact. No new packages,
source downloads, teacher calls, paid compute, source uploads or checkpoint deletion.
New candidate tensors stay in ignored Mac storage; no new Pi-copy claim.

## Keep change stop

Keep exact resume, source/time identity, per-field measurements, raw predictions
and same-case preservation gates. The first failed gate stopped wasted updates
and avoided consuming another local holdout evaluation.356engineering tests and
four subtests pass; they do not improve or measure coaching quality.

Change: the equal-field objective alone is insufficient under this fixed six-row
recipe and retention requirement. More loss engineering should not be presumed
to create useful movement coaching. The next experiment needs an explicit data/
retention hypothesis: source-grounded normal/held/standing applicability examples
with eligible training-pool replay or a separately justified representation change.
Do not train on the old monitoring panel merely because it is easy to inspect.
Use an admitted larger training batch rather than imply100sources were fitted.

Stop this branch; no automatic LR sweep, reset, extraepochs or crop variant.
This rejects the declared recipe, not all possible field-normalized objectives.
Report the user-visible result honestly: no useful positive coaching gain, old
activity regressed, current coach still unvalidated. New bounded work needs its
own previous/proposed settings, source eligibility and frozen quality criteria.
