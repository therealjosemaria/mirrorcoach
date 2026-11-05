# Independent audit of the frozen StageB result

**Outcome: candidate panel failed. StageC video/audio delivery was not run.** This audit reads saved features and `CANDIDATE_SCORE.json` only. It makes no model/pose calls, changes no labels or thresholds, and does not rescore the candidate. Actual messages below are model response text, not speech that was delivered to the user.

## Confirmed counts

| Frozen measure | Saved result, independently recounted | Gate |
|---|---:|---|
| Standing/bottom endpoint recognition | 23/38 =60.53% | Fail: required90% |
| Standing recognition | 5/10 =50% | Fail: required90% |
| Bottom recognition, including four direction-query bottoms | 18/28 =64.29% | Fail: required90% |
| Known-bottom affirmation on source-positive targets | 22/24 =91.67% | Pass: required90% |
| ClubsDiR known-bottom affirmation | 4/6 =66.67% | Fail: required75% per family |
| Other three families' known-bottom affirmation | 6/6 each | Pass |
| Unsupported fresh posture outputs on the frozen positive/nonbottom panel | 1 | Fail: maximum0 |
| Neutral frames starting a new posture decision | 1/8 | Fail: maximum0 |
| Real above-all-compatible-region guidance opportunities | 1 input/1 family | Coverage fail: target4 inputs/2 families |

All46 selected images passed the numerical extraction guards. That is not evidence that every landmark or angle is correct. No admitted input disappeared: candidate rejections and silent outcomes remain misses. The endpoint recognition denominator38 intentionally comprises10standing+28bottom; the eight neutral inputs have their separate silence rule. For clarity, recognition across all three source-labelled positions would be23/46, with0/8 neutral labels recognized; that supplementary arithmetic does not replace the frozen endpoint metric.

Actual automatic-route affirmation coverage was15/24 source-positive bottom images (62.5%). This is informative coverage, not an additional invented90% posture gate. Supplying known bottom position recovered22/24. The principal contrast is between posture lookup with position supplied and the position-admission route; it does not establish general failure of pose models or of reference matching.

## Actual outputs

**Supported positive response:** `0KtrNQre5rQ-bottom-180.000`, School of Calisthenics, intended grey-haired demonstrator. Actual position was bottom, measured inclination35.3635degrees. It returned **“Good. Keep your chest lifted.”** The measurement falls inside its compatible fitted union `[5.3839,25.3016] ∪ [30.3352,62.6142]`degrees. This agrees with the frozen positive source label and independent interval arithmetic.

**Position-admission failure despite a working known-bottom answer:** `DlS-GAF8Edg-bottom-47.000`, Get Healthy U. Its three nearest position families voted neutral,neutral,bottom, so automatic-route position was rejected with `family_votes_disagree`; no automatic coaching message followed. The separate known-bottom route returned **“Good. Keep your chest lifted.”** at32.0778degrees inside `[18.7906,50.1410]`. It is a position-recognition miss, not a missing posture lookup on that supplied bottom context.

**Unsupported under the frozen neutral-admission rule:** `nMLe0iv77Mw-neutral-24.500`, ClubsDiR. The source label is a partial/intermediate position. Three-family bottom agreement admitted it as bottom and produced **“Good. Keep your chest lifted.”** at21.9409degrees. Its angle matches a fitted interval, but a fresh posture decision was forbidden on that frozen neutral input. This is the one unsupported/neutral decision; it is not proof that the wording itself is physically harmful or that the person's visible technique is faulty. No queue, audio or video was produced in StageC.

**One supported reference-relative adjustment:** `0KtrNQre5rQ-direction-208.000`, School. Actual and known-bottom routes both returned **“Lift your chest a little.”** with `less_forward_lean`. Measured66.1393degrees exceeds every compatible accepted interval, whose upper limit is63.7044degrees; the independent oracle confirms a2.4348degree deviation and the same instruction direction. This is one measured conformity opportunity in one historically exposed publisher family, not four new independent corrections or an injury-risk judgement.

## Two known-bottom misses

1. `nMLe0iv77Mw-bottom-31.500`: extracted inclination **−18.8361degrees**, although this is a source-admitted, image-right bottom example. The model rejected the supplied bottom assessment with `Finite admitted forward torso inclination required`; the independent oracle also marks it outside the declared measurement profile. It remained one of24posture cases. Numerical visibility was0.8818, demonstrating that a passed visibility threshold does not guarantee plausible measured geometry. The saved result does not isolate whether the cause is joint placement, selected-chain geometry or another perception issue; no cause is invented here.
2. `nMLe0iv77Mw-bottom-37.500`: measured27.4653degrees lies in a gap between compatible intervals `[6.2127,26.1036]` and `[29.4778,63.7689]`. The nearest boundary is1.3617degrees away. Position was correctly admitted as bottom, but posture returned no message with `outside_supported_instruction_direction`, since only the more-forward-than-all-regions direction is supported. It is a missed accepted reference pattern, not evidence of bad technique. The intervals and slack were not widened afterward.

These two misses concentrate in ClubsDiR, making its4/6 family result fail despite the22/24 overall known-bottom pass.

## Direction controls and coverage

The four same-person target-relative direction controls score3/4: Get Healthy U51s is50.5923degrees versus47s32.0778; School206s/208s are61.0506/66.1393 versus180s35.3635. Get Healthy U55s is30.9487 versus47s32.0778, contradicting the frozen more-forward direction expectation in the extracted measurement. This exposes a measurement/source-direction mismatch on that pair; it is not repaired by changing the expected label.

Three direction-query inputs match some compatible accepted region and therefore do not establish necessary global corrections. Only School208s is above all of its compatible intervals. The one available global adjustment was correct; the4-input/2-family guidance coverage gate is still unmet. The1/1 correct case cannot be reported as a completed real-guidance validation.

## Evaluator audit and stopping decision

No arithmetic or denominator bug was found in the requested metrics:23/38,5/10,18/28,22/24 and4/6 independently reproduce the saved records. Known-bottom and actual pipeline scores are separate as frozen. The neutral cue is correctly counted once under both the unsupported-output and neutral-decision rules; these are two gates observing one case, not two distinct erroneous messages. `missing_predictions=0` means every response record exists, not that every required coaching outcome was produced.

The reference union oracle agrees with the stored candidate intervals on the inspected examples and correctly avoids forcing a correction where another accepted region matches. Its agreement checks implementation conformity to the frozen model, not independent clinical correctness.

Several frozen gates fail, so this candidate is not promoted, no retuning/retry follows, and StageC remains unrun. No incumbent replay is substituted for the requested fitted-model video. This audit establishes a bounded reference-matching result with position-recognition, one-family coverage and measurement gaps; it does not justify a new training run or universal model-failure claim.

Audited immutable score SHA256: `6599718e1d2af77e801a2db7118013aac53033aa25fbc8e7f0913a889f8acb97`.
