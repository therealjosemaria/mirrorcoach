# Hip cue delivery repair — passed

The missing hip affirmation now plays naturally after the torso cue. The repair
uses the same cached Washington video evidence, measurements, activity decisions,
processing-delay timeline and Michael audio. **No model, posture threshold,
reference fit, source data or earlier result changed.**

Final video: [Washington Air Squat — three cues with Michael](../../docs/review-videos/washington-coaching-hip-delivery-fixed-michael.mp4).
22.4 seconds, 1,074,366 bytes, H.264/AAC fast-start MP4. Audio is embedded; there
is no separate audio deliverable. The original two-cue video is preserved.

## What was wrong

The original pipeline correctly confirmed positive hip-back movement and offered
“Good, hips back.” at original 41.027 s. It had to wait behind the torso speech
and the two-second quiet gap. Ascent made the current lowering-only assessment
unavailable, which revoked the queued observation. An observation-validity rule
was incorrectly serving as an exact-phase speaking rule.

This was a **delivery-policy problem**, not a new failure of **MediaPipe Pose
Full**, **MCG-NJU/VideoChat3-4B**, or the **Reference Posture Model**. No additional
inference was needed to identify or repair it.

## Focused fix

`mirrorcoach/recent_coaching_observation.py` adds an opt-in adapter. An already
confirmed pending **hip affirmation only** may bridge a neutral phase for at
most six seconds from its original observed frame. This allows one brief existing
utterance and its two-second quiet gap to finish. The adapter preserves the
original evidence ID, timestamp, measured value and reference; it creates no new
event, confirmation sample or fictitious current measurement.

Fresh observable hip/leg pose and active activity remain required. Pause/unknown
activity, missing/stale current pose, person/exercise/view change, reference
change, contradictory admitted hip evidence or expiration cancels pending
praise. Only named neutral phase conditions may bridge. Unexplained missing
evidence cannot. Stance, torso and corrective cue freshness remain unchanged.

The previous GatedCoach, old replay, model criteria and historical scores are
unchanged. `delivery.RecentHipCoach` is the explicit repaired integration; it is
not an automatically deployed live-camera route.

## Actual replay

Source: **Washington Park Chiropractic — “How to Perform a Squat / Part 3: The
Air Squat”**, source ID `MdUaeVJGyR0`, original 27.0–49.341 s. Credit:
https://www.youtube.com/watch?v=MdUaeVJGyR0 . This previously exposed training-pool
source is not a held-out accuracy test or a public redistribution license.

| Clip time | Actual embedded speech | Result |
|---:|---|---|
| 1.830 s | “Good stance.” | Original text and timing unchanged. |
| 12.826 s | “Good, keep your chest up.” | Original text and timing unchanged. |
| **16.400 s** | **“Good, hips back.”** | Recovered original pending affirmation; finishes at 17.595 s. |

The recovered cue refers to native original **40.999 s**. At playback its age is
**2.401 s**. Its unchanged hip-back displacement is **+15.709 pixels**, with
admitted knee bending and same-view lowering evidence. The video explicitly
labels this as feedback from the observed lowering. The current measurement
overlays continue showing the latest received pose independently.

All three are component affirmations; **no corrective speech was added**. There
are no overlapping cues. The original turn/pause (35.8–38.4 s) and final standing
period (45 s onward) are silent in the decoded final AAC track. Activity decisions
are unchanged, including their processing delays and confirmation lag. Supplied
person/view/setup context remains supplied; the repair adds no new recognition.

## Verification

- **35 focused checks passed:** 27 core-adapter cases and eight delivery cases.
  They cover phase bridging, duplicate avoidance, immutable evidence, correction
  exclusion, contradiction, pause/unknown, context/reference changes, missing,
  stale/future pose, expiry, long queues and unchanged non-hip freshness.
- Required repository suite: **751 passed, two existing skips, 24 subtests
  passed**. The existing pytest configuration warning remains.
- Both activity panels reproduce exactly: **Tabata 44/44 and 214/214; FITTR
  44/44 and 65/65**. This repair does not modify those activity rules.
- **2,831 protected files and the Git index are unchanged.** Source files,
  landmark/reference outputs and the original video remain intact.
- The final MP4 fully decodes, uses H.264/AAC and fast-start metadata, and has
  audible decoded speech in all three cue windows. Hip speech RMS is **0.09194**;
  decoded audio during both pause periods is zero. The recovered-cue frame was
  visually inspected.
- Verified result reached in **485 seconds**, inside the frozen 45-minute bound.
- **Zero new pose/model/audio-model calls, training steps, refits, cloud calls,
  source downloads or newly evaluated recordings.** Speech reuses the existing
  **Kokoro-82M v1.0 int8 ONNX, American male Michael** cache.

Frozen criteria: `CONTRACT.json` / `FREEZE_SHA.json`. Actual decisions:
`COACH_REPLAY.json`, `RETENTION_TRACE.json`, `SUMMARY.json`. Checks and media:
`VERIFICATION.json`, `MEDIA.json`. Prior model timings and exclusions remain in
the complete-coaching-transfer report.

## Methodology review and next boundary

The positive increment is concrete: **two delivered components became three**,
without more data, training or model calls. Dividing measurement validity from
speaking validity removed the unnecessary phase gate. Bounded evidence age and
negative controls prevented that relaxation from becoming unlimited stale praise.

This is still a **cached causal replay**, not simultaneous camera/inference/audio
latency measurement. The next useful milestone is running this integrated policy
against a continuous local video clock with actual inference and playback
callbacks. That would test scheduling under real workload before using the phone
and glasses again. It does not require another model or training experiment.
This next runtime task is not claimed as completed here.
