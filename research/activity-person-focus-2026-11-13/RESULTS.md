# Tabata person selection and focus repair — 13 November 2026

**Person selection is fixed on the reviewed cached Tabata panel.** One supplied seed identifies the exercising woman; appearance and position continuity select her in183/183person-visible samples, with no target on31title/credit samples. FITTR retains44/44original checkpoints and65/65full-video gate checks. The existing restart at169s and continuity through170/171s are preserved.

## What changed

The old route selected the largest person rectangle independently in each image. That often selected the taller standing trainer. The isolated `SeededPersonTrack` instead uses a reviewed seed atT4 (cached box1, woman left of trainer), fixed two-region RGB appearance histograms, and recent bottom-center continuity. After a gap, appearance is used to reacquire the target; unmatched appearance is not assigned to a distractor. No exercise labels, squat-depth feature, future frame or automatic sex/trainee classifier enters selection.

Crop contact sheets covering all214Tabata observations were reviewed. The woman happens to be the left person in this recording; that is only an evaluation crosscheck, not the tracker algorithm. Reversing every later detection list retained the same identity on all210post-seed samples. Controlled tests also move the colored target to another location after a gap.

The first identity-only candidate changed94crop inputs. Correct identity alone was insufficient: the surrounding square still included the bending trainer at101–104s. VideoChat3-4B returned lowered posture in several standing frames, leading to five new full-video activity flags at101–105s. That candidate's score remains frozen as failed in `activity-person-lock-2026-11-13/SCORE.json`.

A separately frozen crop-only followup keeps the exact selected identity. If another cached person rectangle intersects the surrounding square, it uses the selected woman's own tight rectangle. Prompt, checkpoint, native frame, precision and RestartActivity do not change.112changed crops were rechecked, giving206local model calls in total within the original214call ceiling. No new person detection, pose inference, training, cloud, online downloads or source decoding was used; all images came from the existing native-frame cache. The final replay reuses167identical inputs from existing ledgers, including every FITTR answer.

## Actual final outcomes

| Measure | Before person repair | Final |
|---|---:|---:|
| Tabata reviewed target selection |largest-area route sometimes selects trainer|183/183visible samples select woman|
| Tabata full-video gate checks |176/214|198/214|
| Tabata original checkpoints |43/44|43/44|
| FITTR original checkpoints |44/44|44/44|
| FITTR full-video gate checks |65/65|65/65|

At101,102,103,104s the tighter crop's actual VideoChat3-4B posture answer isA/upright. The controller remains inactive through the box-adjustment interval instead of opening at101s. It opens at106s during the woman's next squat bout. FITTR pause42s and restart44s are exactly retained; Tabata pause161s/restart169s and upright-top continuity170s are retained. No previously passing checkpoint or full-video gate check from the pre-person-repair baseline becomes a miss.

The rejected square-crop candidate scored203/214but included five new idle false openings. Final tight focus scores198/214: those false openings are removed, while ten early-bout matches from that rejected candidate are lost. They are not counted as retained approved capability. The unchanged initial-start history requires sustained lowered posture; alternating lowered/standing observations in the first bout delay entry until78s. This is a remaining posture/history gap, separate from which person is selected. The full Tabata panel still has16misses (63–77s and168.75s), so this is a successful person-selection repair, not a claim that whole-video activity recognition is complete.

Both recordings are exposed development data. The complete-video gate labels are assistant visual annotations;183/183is a reviewed target-box match, not a general identity-tracking accuracy estimate. One manual target seed is required. Similar clothing, occlusion, crossings and other footage remain unvalidated. A cached detection box is not pixel segmentation: another person can still overlap its interior, although these checks resolve the observed errors.

## Verification and timing

32focused tests passed:9tracking,5answer-assembly,4distractor-focus and14retained restart/replay tests. All279chronological prefixes reproduce their corresponding complete outputs; every FITTR replay row is exactly identical to the prior accepted replay. New crops cannot inherit old wrong-person answers. Frozen data/prompt/precision/criteria/code hashes verify. Both inference workers completed normally with network connections disabled and frozen local weights.

2,648pre-existing files protected before person tracking and2,671protected before tighter focus remain unchanged, including the Git index, working coach, prior restart rule and all old results. The first failed candidate is preserved. Final assessment code hashes are saved separately from inference implementation hashes. AUDIT.json records the checks.

The112focus inference calls took87.44s after29.83smodel load; median processing0.726s on prepared cached crops. The earlier94calls took75.47s after27.28sload. These are separate local runs and selected image subsets, not a controlled whole-pipeline benchmark or measured live latency. No queue scheduler or speech route changed, and no video/audio was rendered.

The useful refinement was to separate identity selection from the amount of surrounding scene visible to the posture model. Each was changed and tested in turn, with the first regression retained instead of hidden. Existing cached frames and detections avoided repeating acquisition/detection; only changed inference inputs were rechecked. Preserve this selection/focus candidate separately from the working coaching route; investigate the remaining initial-start history independently.

See DECISIONS.md for all279final raw postures and activity decisions; SELECTIONS.json for each selected person/crop; SCORE.json for the unchanged event/panel criteria; and AUDIT.json for preservation. The before/after crop figure is in `benchmarks/private/activity-person-lock-2026-11-13/before-after.jpg`.
