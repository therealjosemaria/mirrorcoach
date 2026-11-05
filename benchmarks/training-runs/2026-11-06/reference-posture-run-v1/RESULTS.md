# Reference posture run v1 — candidate rejected at evaluation

The authorized full cycle started, prepared references, fitted once and calibrated once, then **stopped at Stage B** when frozen evaluation failed. The working coach is preserved. This is not a completed working-video milestone; Stage C did not run and no replacement video or audio was uploaded.

## Actual results

| Frozen measure | Actual | Required | Result |
|---|---:|---:|---|
| Known-bottom accepted-pattern affirmations |22/24 (91.7%)|90%|Pass overall|
| Lowest family affirmation rate |4/6 (66.7%)|75%|Fail|
| Standing/bottom recognition |23/38 (60.5%)|90%|Fail|
| Standing recognition |5/10 (50%)|90%|Fail|
| Bottom recognition, including four direction queries |18/28 (64.3%)|90%|Fail|
| New neutral posture decisions |1/8|0|Fail|
| Actual global-guidance opportunities |1 case /1 family|4 cases /2 families|Coverage gap|
| Actual guidance on that opportunity |1/1|All correct|Pass narrowly|

The actual autonomous pipeline affirmed15/24 accepted bottom examples (62.5%);22/24 refers only to posture matching with the bottom position supplied. All46 pre-admitted inputs remain in the report. Neutral positions have their separate silence criterion and are not silently folded into the38endpoint denominator. Four target-relative direction comparisons passed3/4; they are not four necessary global corrections.

## Actual responses

- **Get Healthy U,47.000s, accepted bottom:** known-bottom output `Good. Keep your chest lifted.` The automatic position route rejected conflicting votes and gave no cue.
- **School squat,208.000s, direction query:** `Lift your chest a little.` Measured66.139° exceeds the highest compatible accepted boundary63.704° by2.435°. Both automatic and known-bottom routes gave this direction. This means reference-relative difference, not injury or bad-form diagnosis.
- **Clubs DiR,24.500s, source-labelled neutral:** `Good. Keep your chest lifted.` This is a fresh decision on an input where the frozen task required no new posture decision. It is a task-gate violation, not a claim that the sentence is universally inappropriate during a known squat exercise.
- **Clubs DiR,31.500s, accepted bottom:** no cue; measured−18.836° falls outside the frozen nonnegative forward-inclination input profile.
- **Clubs DiR,37.500s, accepted bottom:** no cue;27.465° falls between compatible intervals[6.213,26.104] and[29.478,63.769]. It is outside the profile's supported chest-lift direction.

## What was learned

Reference matching and position recognition must remain distinct. Ten endpoint misses were conflicting family votes, four exceeded calibrated class distance, and one bottom was classified neutral. Saved lower-body neighbourhoods overlap across source-labelled positions. The torso reference bank performed better when the bottom position was provided, but its weakest family still failed. The cause of each geometric discrepancy is not established by these numbers alone.

The larger accepted region also means three of four preselected direction-query images are not necessary global corrections. Do not force them into correction labels to meet the coverage target. The one real correction is useful narrow evidence, not proof of generalized coaching.

## Data and execution

Screening stopped after the additional Carl Baird calibration family was admitted:45recordings preprocessed,42visually reviewed. The original62-image packet had7usable fit families because all3Hawkes bottoms failed frozen heel/toe visibility checks. Three already-reviewed CrossFit images were appended without more screening, downloads, preprocessing or altered thresholds. Original rows and failures are preserved.

Recovered packet:65source-admitted images,13recordings,20,941,935bytes;60usable rows. Fit37rows from8families, calibration23rows from4disjoint families. Three rejected Hawkes rows plus two standing misses stay recorded. One fit and one calibration,111total new pose calls,zero retries,zero neural updates,zero paid compute and zero new dependencies. All calls remained below500A+B/650total. No sealed-final source was used.

Candidate SHA256:`6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74`. Private artifact:`benchmarks/private/reference-posture-run-v1/candidate/model.json`. Raw poses and media remain private. `FIT_INPUT_LOCK.json`, `FIT_RESULT.json`, `CALLS.json`, stage locks and source packets preserve reproducibility. Candidate is rejected, not a new incumbent or validated rollback.

Before the first scoring call, an evaluator error-handling defect was corrected: out-of-profile angles now remain explicit misses rather than aborting the panel. `STAGE_B_IMPLEMENTATION_ERRATUM.json` preserves both code hashes. No source labels, model parameters, acceptance thresholds or denominators changed.

## Verification and stop

623tests passed,2skipped,4subtests passed; one pre-existing pytest configuration warning. Fit-runner and replay-builder synthetic self-checks pass. Engineering tests are not coaching-accuracy evidence. All13protected file hashes exactly match; no production integration occurred. The prior behaviour replay was not rerun and no broader preservation claim is made.

The Stage-C replay builder and renderer are tested code but **unrun on this candidate**. No audio/video delivery verification or complete milestone is claimed. See `STOP.json` and `evaluation/CANDIDATE_SCORE.json` for immutable scores. No automatic second fit, threshold change, source expansion, training or replay follows.

## Methodology reassessment

Keep: frozen source labels, explicit family separation, cached perception reuse, independent interval arithmetic and separate recognition/posture scores. Improve next: require an early endpoint-separability check on a tiny source-labelled subset before spending effort on full reference preparation. Treat the need for new positional labels or features as a distinct hypothesis; do not relax consensus after seeing validation failures. This panel is now exposed monitoring evidence, not an untouched future test.

A proposed next bounded task is a read-only inspection of six existing saved endpoint neighbourhoods, to distinguish source-position label mismatch from representation overlap. Zero new images, pose calls or fits. It is proposed only; not executed or automatically authorized by this stopped run.
