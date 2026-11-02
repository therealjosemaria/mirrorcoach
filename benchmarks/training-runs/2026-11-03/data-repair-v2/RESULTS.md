# Subject/scope repair — frozen, training not started

Reviewed all86previous training rows through60distinct review windows,plus the
2omitted hold windows. Restored4hold task rows,then excluded22rows with ambiguous
subject/temporal/view support. Final68examples=24new+44replay,43windows,26source
videos/26publishergroups. Sources remain retained;exclusion is not deletion.
Old snapshots remain unchanged.26videos is the proposed pilot,not the collection
size;the latest reserved source pool is77.

Every admitted example has neutral clothing/position subject identity,review-image
hash,explicit interval scope and coarse phase-kind. Original unverified phase
strings survive only as provenance;do not assert complete reps,exact phase times
or3Dbiomechanics. Instructor narration/criteria/targets/language are preserved.
Multi-person IUexample now identifiesgrey-shirtedpersonright,notblackcoachleft.
Other overlapping/partial/mixed-onset windows are excluded,not relabelled by guess.
General next-repetition instruction remains distinct from a verified correction.

Restored holds:YvTlg_gW4B4 140–144s and FoQzGbnn9Cg153–157s,coach+pressure each,
Spanish retained;hold/abstention targets unchanged. Replay is now22windows,not
21+2=23,because the mixedPaulSandburg10–14s transition was excluded. Behavior
coverage is explicit;no cleantransition-class example is admitted from this batch.
The combined repair is a data bundle,not a single-subject-field causal ablation.

QA:all68source/family assignments match frozen v1 training pool;62existing review
windows inspected,21unique new actual16-frame model inputs decoded and reviewed,
source/review hashes checked,restored8framehold caches present. One existingH264
mmco warning persisted;allselectedframesreturned andreviewed;not claimingall
sourcecodecsperfect. No newASR,teacher,studentinference orweightupdates.
9admission-safeguard tests+2reconstruction tests pass;fullsuite300tests.
Reconstruction from immutablecontrol+originalsplit+overlay reproduces exactSHA:
e1be6b8001be4341a844fc5620994293ac34e430d784a4426f1735510b8cff74.

Prepared run:subject_scope_training_2026-11-03/run.py. Do NOT import this runner
as a helper;it executes when launched. No run has started. Parent must present
pre-run-settings.json before any weight update under the mandatory numericreport
protocol. Candidate startsstep152+Adammoments,notrejected304;optimizationmatches
lastcontrolled2e-5branch. One152update data-correction run is proposed,not a sweep.
Sampler68+68+16 yields52rows twice/16thrice,planned53new/99replayupdates and11hold
updates. Settings and stricter grounding/hold acceptance are explicit,not optimal
values. No guarantee of improvement. Keep final test sealed.

Rebuild command from repository root (use external restored artifacts):

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/repair_training_data.py \
 --control "$CONTROL" --original-split "$ORIGINAL_SPLIT" \
 --overlay benchmarks/training-runs/2026-11-03/data-repair-v2/repair-overlay-v2.json \
 --family-split "$FROZEN_V1" --output "$OUTPUT" \
 --expected-control-sha256 6c39f1464c49a276e2752141b7a225f49e3899a064a736cf59ea60d2488fcfe1 \
 --expected-output-sha256 e1be6b8001be4341a844fc5620994293ac34e430d784a4426f1735510b8cff74
```

The full correcteddata and review images are external artifacts,not committed
media. The compact overlay,sourcehashes,controls and code permit exact reconstruction.
Piarchive is backup;Mac-specific record paths must be resolved explicitly if moving
the activeworkspace,and any relocation version/hash recorded before training.
