# Fast posture observer plus one activity history — 13 November 2026

**FITTR passes this offline source-time replay; Tabata does not.** The faster posture prompt is useful, but its single history rule needs a targeted change and the largest-person selector needs identity continuity before use on a multi-person scene.

## Frozen experiment

- Original `MCG-NJU/VideoChat3-4B`, revision `9f6107bdfee9686dfe493444022f5cf79a1a6acf`, unquantized FP16 on Mac M1 Pro MPS. Frozen weights; exact earlier successful posture wording from the factor investigation.
- Each independent request sees one current person-cropped image, with the same 50,176-pixel budget and greedy label output. Apple Vision revision2 full-person rectangles, largest area, 3%padding square, full-frame fallback. There is no supplied target-person identity, scene mask, active interval, setup label or future frame.
- Exactly one existing `CausalActivity` instance per recording: first observed posture establishes the initial state;2seconds continuously upright marks inactive;1second continuously lowered marks active; brief upright tops retain established activity. No additional confirmation filter. Missing/other is reported and closes the gate.
- Both complete recordings decoded at1Hz, original evaluation timestamps added, and final native frame included. Tabata212seconds/214observations; FITTR64.58seconds/65observations. This covers the full duration at the stated cadence, not every video frame. Source images are strictly past each decision; native selection can differ by one frame from earlier schedules.
- Settings, complete-video expectations and contracts froze before inference. Six focused tests cover sampling, history, unknowns, delayed output and original event deadlines. Original44checkpoints per source are retained, projected to active/inactive. This observer does not distinguish setup from a break or recognize returning intent before a lowered position.

## Outcomes

| Recording | Original checkpoints | Complete-video gate checks | Median model processing |
|---|---:|---:|---:|
| In Motion: Tabata Air Squat — ORIGINAL |39/44, fails|171/214|0.806s|
| FITTR — Bodyweight Squats, Proper Form & Technique — ORIGINAL |44/44, passes|65/65|0.802s|

The full-video gate expectations are assistant visual annotations from timestamped source sheets reviewed before inference, not independent PT labels. They include titles and idle periods, so their totals are not exercise-recognition accuracy. Inactive, other and unknown can all keep the gate closed; unknown does not pass the original binary activity checkpoints. Both recordings are exposed development footage.

### FITTR: useful positive result

The six earlier errors F9,F12,F23,F27,F42,F43 are resolved. Its raw posture observer says upright at the four setup cases and both pause cases. Activity opens at29s, closes at42s, resumes45s, and closes on the outro at53s. There are no extra activity changes in the complete recording. All3 original event windows pass. This is an instructional standing pause, not a natural gym water break.

### Tabata: exact remaining causes

- Original44point panel misses T139,T168.75,T169,T170,T171. Activity starts140s, break closes161s, restart does not open until172s; the original restart window168.5–170s fails.
- At169s the model correctly observes lowered posture. At170s it correctly observes an upright repetition top. That cancels the pending1second lowered confirmation;171/172s finally re-establish activity. The evidence points to the history requirement rather than incorrect posture at those specific frames.1Hz sampling can miss transitional motion; continuous lowered evidence is not equivalent to evidence of recurring squats.
- In earlier two-person segments, largest-area cropping switches between the standing trainer and the exercising woman. Saved full/crop comparisons at61s and110s show the trainer selected; at68s and121s they show the woman. This contributes to missing the61–83s bout and portions of106–129s. No target identity tracking was supplied or added to rescue results.
- All43 failed full-video gate checks are misses of expected activity. No false gate openings were observed in the clearly idle sections of this frozen full-video panel. That does not validate silence for arbitrary walking, floor activity or water breaks.

## Timing and delivery

279model calls took258.95s after a25.99s model load. Median Apple Vision detection cost was0.026s Tabata/0.025s FITTR, measured separately. Median combined detection+model is about0.83s; capture/decoding, writing detector inputs, live scheduling, networking, concurrent pose and speech are excluded. No audio/video was rendered.

A sequential queue simulation uses measured processing costs while retaining source timestamps for history. FITTR's actual source-time pause result42s becomes available at42.863s; restart45s becomes available45.823s. Against the unchanged exact decision deadlines this yields43/44, not a live pass. Maximum FITTR lag1.48s.

Tabata had processing outliers of6.32s and15.29s, so an every-sample queue accumulated26.52s maximum lag and16.29s final lag. Its delayed original panel scores26/44. Median speed alone is insufficient; a live implementation would need to avoid working through stale queued images and then be tested under that scheduler. These are simulations of measured costs, not measured live latency or controlled OS-stall diagnosis.

## Preservation and process review

279local activity calls,279person detections, zero new pose calls, cloud calls, training, online downloads or production-route changes. All2,604protected pre-existing files and Git index match their prior hashes. Worker exited normally. Network access was disabled in the inference process; weights and input caches were verified. The incomplete first restricted preparation attempt was preserved; no model calls occurred in it.

The initial generic binary scorer omitted the original Tabata event checks; this omission was corrected without changing criteria, inputs, model outputs or the history rule. First scores and the correction record are retained; final scorer tests include a late restart and stale inactive state that must fail. Final hashes identify the corrected scorer separately from its pre-inference version.

What improved: one explicit observation task plus one history layer repairs FITTR and reduces typical model processing to0.8s. What the whole-video test exposed: selecting the correct person and preserving squat continuity through upright tops are separate problems. Neither requires another model or training to diagnose. The next bounded repair should use these cached posture answers to change only the history's restart condition in the woman-only Tabata segment, with FITTR as a fixed regression check. Person identity should be addressed as a separate input-selection change; do not retune the prompt or add another confirmation layer at the same time.

Every raw answer, state and simulated availability is in DECISIONS.md/REPLAY.json. Full-video scores, original scores, input manifests, frozen criteria, code hashes and preservation checks are saved alongside this report. No experiment was promoted to the working coaching pipeline.
