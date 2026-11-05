# Working approximate-reference coaching replay

**Delivered:** Healthfx — Body Squat, a physiotherapy perspective — COMPLETE ORIGINAL, approximately1minute50seconds. One final WebM with American male English speech embedded, mathematical overlays, actual fitted-reference torso decisions and preserved stance/hip-start coaching.

[Watch/download the final video](../../../../docs/review-videos/healthfx-approximate-reference-coaching.webm). Coaching begins at0:49.4; torso guidance is spoken at1:09.33. The original source introduction is visible without coaching before0:49.

## What changed

The user explicitly authorized continuation under the Approximate Reference Coaching Principle. A known squat exercise is sufficient context for useful component guidance; exact endpoint recognition is supporting information rather than a cue veto. This is a separately versioned contextual replay, not a retroactive pass of the earlier evaluation.

The same fitted reference bank6950ba79 is used unchanged: same features, scaling, reference families, three-family retrieval, calibration and accepted regions. No refit, numerical threshold change, pose detection or neural training. The old rejected endpoint classifier remains informational; its predictions are retained. No claim of autonomous exercise identification is made.

## Actual spoken result

| Delivery | Actual words | Evidence |
|---|---|---|
|0:49.40|Move your feet a little farther apart.|Preserved stance-width observation at49.40s|
|0:54.40|Good. Keep your feet at that width.|Preserved stance/reference match at54.40s|
|1:04.60|Good. You moved your hips back.|Preserved initiation evidence at64.60s|
|1:09.33|Good. Keep your chest lifted.|New fitted-reference match evidence at67.60s|

The torso cue is generated from two consecutive current reference matches, not a hand-assigned cue timestamp. At67.40s inclination27.244° matches18.592–55.415°; at67.60s inclination21.139° matches18.752–55.255°. These retrieved regions use three other families; Healthfx's own family is excluded from retrieval. The learned7.038°calibration slack is an empirical tolerance,not a confidence guarantee.

Speech is queued naturally within the known ongoing exercise, with quiet gaps of2.44,7.43and2.00seconds. The video displays the earlier evidence time and cue measurement separately from the current frame. A later raw nonmatch does not rewrite that earlier observation into a fault or force another instruction. Repeat messages are suppressed.

## What is visible and assessed

The complete109.69second source remains visible at normal speed. Cached measurement coverage is112ordered samples in49–72.0s. Stance is the front-view component; fitted torso reference matching is the side-view component in64.2–72.0s. Two recorded hip-start observations are displayed only at64.6and68.8s. Intro, transitions without current evidence and the later loaded demonstration remain explicitly unassessed. Foot direction, tempo, repetition coaching and spinal rounding are outside this task.

All40side observations remain recorded:21reference matches,15outside the supported instruction direction,4near-upright returns outside the forward-inclination profile. These are descriptive sample-match counts across a moving demonstration,not a52.5%form-accuracy score or19bad squats. No posture faults are invented for those samples. Per-repetition sampled match coverage is inSUMMARY.json; historical posture and validation scores remain unchanged.

## Verification

The final video has embedded48kHzmaleEnglish audio,nonoverlapping speech,matched captions and measured audible speech windows. Strict full-media decode has empty error output. Setup and torso frames were visually inspected for readable measurements,correct subject alignment and cue-evidence timing; final source progression is retained. FINAL_MEDIA.json records exact hashes,size,duration and levels. The renderer emits only this final video to the archive; all standalone audio,intermediate renders,raw footage,landmarks and the fitted artifact stay private.

Final Python regression suite:631tests passed,two skipped,four subtests passed; one pre-existing pytest configuration warning. These verify engineering behavior,not general coaching accuracy. Independent arithmetic audit reproduced the40angles and36nonnegative reference bands without new model calls. All13protected hashes and the earlier evaluation scores are unchanged.

## Methodology review

Useful progress: the learned references now drive audible guidance in a complete offline replay,without making precise phase classification a prerequisite. Preserve that separation and evaluate the usefulness of each component cue in its known exercise context. Display queued-cue evidence separately from instantaneous measurements. Keep hip initiation separate from later hip travel. These changes advance the requested product behavior without another training attempt.

This is an exposed contextual replay with supplied exercise/view context; it does not establish arbitrary-video or live-glasses performance. Original bank-fitting and held-out results are preserved inreference-posture-run-v1. No further experiment follows automatically.

Source:[Healthfx — Body Squat, a physiotherapy perspective](https://www.youtube.com/watch?v=t_QsjDtqHN4). Source imagery belongs to its publisher; experimental overlays/coaching are added for the existing private review archive. Professional instruction provenance and product paraphrases are documented inSOURCE_CUES.md. Source rights status is unchanged.
