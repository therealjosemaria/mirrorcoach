# Complete local coaching transfer — Washington Air Squat

**Bounded end-to-end delivery passed, with a remaining hip-speech coverage gap.**

Final video: [Washington Park Chiropractic — Air Squat, measurements + Michael](../../docs/review-videos/washington-complete-local-coaching-michael.mp4).
22.4 seconds, 1,150,522 bytes, H.264/AAC fast-start MP4. Only the final video is delivered; its audio is embedded.

## What ran

One existing recording, **Washington Park Chiropractic — “How to Perform a Squat / Part 3: The Air Squat”**, source ID `MdUaeVJGyR0`, original source 27.0–49.341 seconds. It includes front squats, an upright turn/pause, side squats, and about four seconds after the last repetition. Source credit: https://www.youtube.com/watch?v=MdUaeVJGyR0 . This private review derivative does not assert public redistribution rights.

The source belongs to the existing training pool and was previously exposed during hip/language/reference work. It is different from Tabata and FITTR, but **not a blind holdout**.

1. The unchanged seeded-person tracker selected the solo woman. There were 24 Apple Vision person detections.
2. **MCG-NJU/VideoChat3-4B**, original revision `9f6107bdfee9686dfe493444022f5cf79a1a6acf`, unquantized FP16 on the Mac M1 Pro GPU, made 24 current-image posture calls. Actual answers were only `A` (upright) or `B` (lowered). No conditional visibility/lower-body calls were triggered. The unchanged start/pause/restart history interpreted those answers.
3. **MediaPipe Pose Full, MediaPipe 0.10.21**, made 113 native-frame calls at 5 Hz, detecting a pose in all 113. Its asset hashes match the existing frozen model.
4. Existing Python geometry and stance/hip/torso adapters assessed those landmarks. The **Reference Posture Model**, unchanged bank `6950ba79`, selected compatible torso neighbours; Washington's family was excluded from neighbour selection. No reference fitting or neural training occurred.
5. The existing **TechniqueSession / LiveCueQueue** generated and scheduled speech. **Kokoro-82M v1.0 int8 ONNX, American male Michael**, supplied cached approved phrases generated on the local Pi. No runtime network speech request was used.

Supplied context remains explicit: squat selected, reviewed trainee seed, front/transition/side view windows, side facing image-left, and visibly planted front setup. These are not autonomous camera-view or foot-motion recognition. Activity labels and cue timestamps were not supplied to the model or coach.

## Actual speech and evidence

| Clip time | Delivered words | Supporting measurement |
|---|---|---|
| 1.830 s | “Good stance.” | Median of the first three usable setup ratios: ankle/shoulder width 1.054; selected Navy ratio 1.115; relative width **0.945**, inside unchanged **0.900–1.100**. Placement retained through the front bout. |
| 12.826 s | “Good, keep your chest up.” | Current forward torso inclination **9.824°**, inside the selected compatible interval **5.761–39.471°**. A second accepted region was 42.678–64.221°. The cue is component affirmation within the known exercise, not a whole-form verdict. |

Both were affirmations. **No correction was spoken in this recording.** Each starts after its actual pose evidence would arrive, with source-frame age below one second; the two audio intervals do not overlap.

Raw measurements are preserved, including nonmatches. Stance: 41 retained matches; hips: 12 positive admitted lowering observations; torso: 25 inside, 13 below, 1 above, and 74 unavailable observations. Torso below-band observations have no supported reverse cue. These are criterion-match counts with different coverage, not real-world accuracy or a population bell curve. Two-sample stability did not admit the isolated above-band correction.

### Remaining limitation: hip cue cancelled

At original 41.027 s, the coach offered “Good, hips back.” It was queued behind the torso affirmation and then cancelled when a later pose made the lowering evidence unavailable. It was **not played**, and the report does not count it as a spoken success. A second torso offer was also discarded. This exposes a delivery-policy gap: short-lived hip evidence can disappear before the queue can speak, although the user permits useful guidance later within the set. No rule was changed to make this test pass.

## Pauses and processing delays

The offline replay uses **measured service costs**, independent activity/pose workers, and one waiting frame slot per worker. It does not accumulate an unlimited backlog or reveal future frames. New speech requires pose evidence no more than one second old; activity older than 2.5 seconds becomes unknown. No input was dropped at the measured costs; a synthetic slow-worker test verifies that backlog is dropped when needed.

| Measurement | Result |
|---|---:|
| Activity processing, median / maximum | 0.808 / 1.644 s |
| Activity source-frame age on arrival, median / maximum | 0.830 / 1.659 s |
| Pose + geometry processing, median / maximum | 0.0268 / 0.1498 s |
| VideoChat3 cold load | 25.935 s, before replay begins |
| Pose runtime load | 0.394 s, before replay begins |

History transitions and their delayed availability:

| Original frame time | Decision | Result available at original clock |
|---:|---|---:|
| 27 s | Inactive / setup | 28.644 s |
| 31 s | First squat bout active | 32.086 s |
| 37 s | Pause confirmed | 37.809 s |
| 39 s | Second bout active | 39.690 s |
| 47 s | Ending pause confirmed | 47.751 s |

The independently reviewed turn/pause is original **35.8–38.4 s**. Decoded final AAC audio is exactly silent throughout it. Silence also reflects the supplied view-transition admission, so this recording alone does not isolate the activity gate's contribution. Pause confirmation is not instantaneous, and the first-bout confirmation comes after exercise begins. No spoken cue overlaps the ending pause either.

**This is a causal replay of measured local inference costs, not measured simultaneous live camera → inference → speaker latency.** Cold loading, competing-workload contention, networking, and live playback callbacks are not validated. Speech was pre-cached; its synthesis time was measured separately in the private audio manifest.

## Verification and preservation

- Tabata reproduces exactly: **44/44 original, 214/214 full-video checks**.
- FITTR reproduces exactly: **44/44 original, 65/65 full-video checks**.
- **2,790 pre-existing protected files, including the original Git index, are unchanged.** No production route, threshold, model weight, or existing output was edited.
- Required main suite: **724 passed, 2 existing skips, 24 subtests passed**. One existing pytest configuration warning remains.
- Isolated checks: **12 new tests**, **119 existing component tests**, **7 observer-guard tests**, and **17 start/restart tests** passed.
- Final H.264/AAC tracks fully decode; fast-start metadata precedes media data. Decoded speech RMS is 0.0968 and 0.0876; decoded pause peak is 0.0. Presentation crop preserves all detected body points and does not alter inference coordinates. Selected overlay frames were visually inspected.
- **113 pose calls, 24 activity calls, 24 person detections, 35 pre-cached phrases; zero training, refits, cloud calls, or new online videos.** Original assets, frames, weights, voice WAVs, and intermediate renders remain outside Git. The review MP4 is the sole media deliverable.

Evidence: `CONTRACT.json`, `ACTIVITY.jsonl`, `MEASUREMENT_SUMMARY.json`, `MEASUREMENTS.json`, `ACTIVITY_ARRIVALS.json`, `COACH_REPLAY.json`, `SUMMARY.json`, `RETENTION.json`, and `VERIFICATION.json`.

## Reassessment

This moves beyond separate activity and posture demonstrations: another real recording now runs from pixels through activity decisions, landmark measurements, existing references, causal scheduling, and embedded natural speech. Useful quiet is preserved across the pause, without training.

The next focused improvement is **cue validity across the queue**, using this cached hip event: retain a still-relevant within-set affirmation without letting stale, contradicted, wrong-person, or paused advice through. This is a proposed next task, not an automatic rule change. More data, new models, cloud work, and training are unnecessary to diagnose it.

Reproduction uses the existing local research helpers and private model/source caches named in the scripts; those excluded dependencies are not bundled as a standalone installation.
