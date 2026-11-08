# Accepted squat coaching language

This is the durable wording reference for future squat teaching/coaching delivery.
It incorporates the user-accepted Gemini 3.8 Flash High feedback. Reusable text
is implemented in `mirrorcoach/natural_squat_teaching.py`; changing this document
alone does not change speech. The exported videos and historical reports keep
their original words and results.

| Situation | Accepted spoken wording | Evidence requirement |
| --- | --- | --- |
| Lesson opening | Today we're going to learn how to do a squat. | Selected squat lesson; introduce once. |
| General setup | Place your feet about shoulder-width apart, with your toes slightly out. | General teaching option; not a measured toe-angle finding. |
| Lowering instruction | As you lower, move your hips back and keep your chest up. | Teach the sourced practice at a useful point; do not repeat it solely because descent has been detected. |
| Comfortable depth/return teaching | Go as low as is comfortable, then come back up. | General teaching; no universal depth or fixed 90-degree requirement. |
| Stance affirmation | Good stance. | Supported current or retained reference-width match. |
| Stance adjustment | Move your feet a little farther apart. | Supported narrower-than-selected target; not a universal stance diagnosis. |
| Hip affirmation | Good, hips back. | Supported hip-back observation; not whole-form approval. |

The shortened lowering instruction and hip affirmation replace the earlier
presentation's longer wording prospectively. The existing stance adjustment
was already clear and is retained. This update does not add a new correction
branch or establish corrective accuracy from an affirmation-only montage.

## Rules for writing and reviewing new cues

- Use short, familiar, conversational English. Avoid technical measurement or
  reference-model language in speech. Never say bend your hips; bend your knees
  remains acceptable when useful, though the shortened default omits it.
- Give a clear action or reinforce an observed practice. Avoid empty wording
  such as good range, keep good posture, and keep your back steady.
- Keep instructions short enough to leave room to act. Do not pile additional
  body-part instructions into every utterance or narrate every detected movement.
- Prefer timely feedback within the ongoing exercise/set; exact phase timing is
  not mandatory. Drop stale advice if the person/context has changed.
- Preserve quiet intervals and queue speech without overlap. Do not add praise,
  corrections, breathing/tempo cues or closings merely to fill silence.
- Tie every personalized affirmation/correction to its component evidence.
  A wording review may refine language but must not invent observations, a new
  posture rule, or a clinical safety claim.
- Rehearse each demonstrator as a separate session; montage cuts are not a
  continuous trainer-trainee interaction.

## Model-assisted review

Preferred reviewer: Gemini 3.8 Flash High. Supply chronological timestamped video
frames, the actual audio transcript/times, source guidance and the user's context.
Use its feedback as a critique, checking factual and timing claims before adoption.
The working image/Whisper route cannot assess vocal tone or continuous motion.
Ask the reviewer to return timestamped exceptions, concrete changes and limitations;
reserve human review for disputed findings instead of requiring every full video
to be watched. No automatic wording revisions or regeneration follow its verdict.

Evidence: `benchmarks/training-runs/2026-11-09/frame-audio-review-v1/RESULTS.md`
and `PARSED_REVIEW.json`; earlier text-only reviews in
`benchmarks/training-runs/2026-11-08/agy-script-review-v1/`.

Legacy frozen coach/measurement modules retain their earlier messages. New
delivery integrations should consume the reusable wording above rather than
copying phrases from historical renderers. Live phone/glasses integration has not
been updated by this wording-only change.
