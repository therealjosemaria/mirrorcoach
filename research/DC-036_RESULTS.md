# DC-036 — frozen new-recording and MM-Fit held-out-participant check

A prospectively reserved w12 excerpt was acquired and evaluated with DC035-v1
unchanged. Three generated complete cycles produced descriptive comparisons;
one final cycle was censored. No fitting, threshold change or outcome-driven
window/crop adjustment occurred. This is a runnable offline positive typical-motion
candidate with one fresh-participant result within MM-Fit, not a validated gym coach.

## What is actually independent

The [authors' EDA notebook](https://github.com/KDMStromback/mm-fit/blob/master/EDA.ipynb)
contains an explicit Workout-Participant ID mapping, recovered in this cycle.
w12=3; current MM-Fit bank w02=1,w16=5,w19=8. All other previously inspected
MM-Fit sources have IDs0,1,2,4,5,6,8,9; query3 is absent. Thus the prespecified
MM-Fit-only subset genuinely tests a participant not used in any prior MM-Fit
development. This resolves the earlier candidate-mapping uncertainty. Historical
DC034/035 statements describe what was known then; frozen bank artifacts remain
unchanged and the evaluation ledger now records the authoritative IDs.

Marine comes from attributed DVIDS548443 USMC footage. Its performer identity is
not linked to the dataset IDs; attribution is not identity proof. Therefore the
full-bank result is recording-disjoint with external-person uncertainty. A
prespecified secondary result excludes Marine and uses only the21MM-Fit cycles,
providing author-ID-person-disjoint evaluation WITHIN MM-Fit. Neither result claims
absence from pose-pretraining corpora or every external video ever inspected.

## Frozen procedure and actual data

Before movement inspection, `evaluation-lock.json` froze DC035-v1 bank
SHA`f60f9063cff2217455e2e072c2653240bcfc371cc309deb758f489c31842b2a4`,
bilateral_mean metric, model/comparator/extractor/replay/evaluator hashes, source
and fixed window rule. The first factual squat interval is source frames5812–6360,
whole-set count10. Applying the declared30fps navigation rule selected
192.75–200.75seconds. Whole-set activity/count annotations do not label the
8-second excerpt's precise repetition events or technique.

Current original [Zenodo RGB v2 metadata](https://zenodo.org/records/7672767)
confirms CC BY4.0. Full file size3,090,983,399bytes; never downloaded in full.
Bounded exact HTTP ranges transferred10,244,973video payload bytes below the16MB
cap and produced1,167,306bytes of960x540 CFR16fps H264,128frames,8seconds, no audio,
no speed change. Acquisition43.16s. Metadata/label payload546,501bytes includes a
500,001byte notebook read stopped at its size limit; recovery read only its32KB
prefix, which contains the mapping. Large embedded notebook outputs were not
needed, downloaded fully or executed. Factual S3 labels only locate the interval;
no separate label redistribution/training licence was assumed.

Six prespecified frames show unloaded lowering/rising with arms forward and the
required body joints/shoes visible. This passed the predeclared context/visibility
rule, not qualified technique approval. No pose-driven crop or better-looking
window was chosen. Same installed MediaPipe0.10.21Full assets/settings extracted
128frames once,2.328s model processing and2.592s extraction/load wall time. Frozen
DC019 replay prefix checks passed. Its phase proposals are generated, not expert
motion-capture/timing truth.

## Actual frozen result

| Protocol | Reference cycles | Eligible/scored query cycles | Median / minimum / maximum distance |
| --- | ---: | ---: | --- |
| Full frozen bank | 25 | 3/3 | 9.06 / 6.84 / 11.84 estimated degrees |
| MM-Fit-only bank; query participant3 vs1/5/8 | 21 | 3/3 | 9.06 / 6.84 / 11.84 estimated degrees |

Both protocols retrieve the same nearest examples: two cycles select provisional
w02, one selects Jose-accepted w16. Their quality roles remain in output, never
promoted. Per-cycle distances6.8404,9.0623,11.8409; generated total durations
1.6875,1.625,1.5seconds. Real clocks, phase distances, signed side differences and
four-joint excursions are preserved. Model distances are not anatomical degrees
of error or quality/safety scores.

128/128frames pass existing four-angle feature eligibility. Minimum sampled-anchor
visibility exceeds0.981. No estimated foot point lies outside these images; that
is not proof of contact force, heel behavior or pose accuracy. All3generated
complete cycles pass freshness/gap checks;0feature/context eligibility abstentions.
A fourth final cycle remains stream-end-censored and unscored. All3results STILL
withhold correctness and corrective speech due absent calibration/observable-action
validation. “Scored” means descriptive similarity available, not acceptance.

No universal cutoff was calibrated, so there is no good/bad pass rate or coverage
accuracy. Without reviewed technique/timing truth this is only one short held-out
participant's observable typical-motion resemblance. No outcome-driven tuning or
new reference admission occurred. w12 is now consumed validation and cannot be
called fresh in a later cycle.

## Verification and deliverables

`/scripts/evaluate_frozen_reference.py` checks frozen hashes, query identities,
extractor/phase compatibility, sampled view/context gates, cycle freshness/gaps,
source exclusions and no-overwrite behavior. Six in-memory serialized/reloaded
comparisons match (3cycles x2protocols). Full repository suite230passed in3.15s;
existing pytest unknown-option warning unchanged. Six new synthetic-fixture checks
cover no fitting/overwrite, changed frozen/query inputs, context mismatch and
visibility rejection without reusing w12 as training data.

Evidence: `benchmarks/offline-results/DC-036/{evaluation-lock.json,
frozen-evaluation.json,participant-provenance.json,closure-receipt.json}`.
Private source, metadata, visual gate/evidence, features and phase trace are under
`benchmarks/private/offline/dc036/`; source SHA
`c75156051ce847964cb5b2484bf138eb7ce830f50e2fe6f21faedb65f4f76be0`.
The evaluator command/arguments are recorded in `reproduce-command.txt`; it refuses
to overwrite output. Replaying saved features is reproducibility, not another
independent test. No new packages/weights, optimizer runs, paid compute, external
uploads, production/default changes, security changes, code push or glasses work.

## Keep/change/stop and readiness

Keep the provisional typical-motion model, explicit quality tiers, frozen new-source
checks and verified participant mapping. This cycle adds actual reserved-participant
evidence rather than re-auditing old footage. Stop tuning this clip or presenting
three cycles as population calibration, precise causal live timing or correct-form
recognition. Current offline candidate and reproducible evaluation are ready;
reliable anatomical action selection and broader calibration are not established.

Next independent-data step is a SMALL prospectively reserved second participant
with matched exercise/view, followed by the unchanged protocol. The authoritative
mapping identifies w18 as participant7, absent from all prior inspected MM-Fit
people and the current bank; no local w18 movement file was found. Its official
RGB archive entry is a concrete next candidate, not downloaded or inspected here.
MM-Fit participant3 is now consumed; additional workouts from existing IDs do not
create new people. A later separate-domain check would test camera/domain coverage.
More data should address these exact needs, not start another same-source threshold
sweep. No mistake catalogue or manual timestamp work is required for typical-motion
coverage development.
