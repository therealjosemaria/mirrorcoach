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

## Expanded performance-conditioned dictionary

`mirrorcoach/coaching_dictionary.py` stores six supported conditions with three
phrasing alternatives each (18 total). The teaching delivery function in
`natural_squat_teaching.py` selects the group from caller-supplied admitted
performance observations. Supported adjustments take priority over affirming a
different component. Unknown evidence is never converted to praise or a fault.
`variant=0` preserves the previously accepted default; another index selects an
alternative inside the SAME condition. This does not automatically speak more
often, rotate phrases per frame, change a threshold, or detect new body parts.

### stance: matches (affirmation)

Condition: Current or retained stance-width match to the selected compatible target.

- Good stance.
- Good, keep your feet there.
- Good, keep them that far apart.

### stance: narrower (adjustment)

Condition: Admitted current stance narrower than selected target; missing landmarks are not evidence.

- Move your feet a little farther apart.
- Step your feet a little wider.
- Widen your stance a little.

### hips: matches (affirmation)

Condition: Admitted lowering observations show supported backward hip movement with knee bending.

- Good, hips back.
- That's it, you're moving your hips back.
- Good, you're sitting back.

### hips: needs_back (adjustment)

Condition: Admitted lowering evidence supports hip-back guidance; never infer this from a still image, a hold or ascent.

- As you lower, move your hips back.
- Move your hips back as you go down.
- Sit your hips back a little as you lower.

### torso: matches (affirmation)

Condition: Admitted torso inclination matches compatible references at a comparable squat position/view.

- Good, keep your chest up.
- That's it, keep your chest lifted.
- Good, chest up.

### torso: needs_lift (adjustment)

Condition: Supported chest-lift direction toward a compatible reference; not spinal rounding or all out-of-range angles.

- Lift your chest a little.
- Bring your chest up a little.
- Raise your chest a little.

### Source basis and limits

Ten existing cached transcripts were screened; eight contain relevant teaching:
Royal Navy, Healthfx, Washington Park Chiropractic, Emily, Wodstar, We Lift You,
Scott and Hawkes. Athletic and PureGym supplied no matching speech in this
bounded transcript screen, which does not imply their demonstrations lack value.
These are product paraphrases of source-supported practices, not 18 direct
trainer quotations or 18 different proven faults. Narrated instruction is not
a time-aligned fault label. No new pose examples, reference fitting, model
training or real corrective-accuracy test is implied by a richer vocabulary.

The additional sources corroborate stance/hip practices. Chest guidance retains
the existing Healthfx/Washington/Emily grounding; Wodstar's lumbar-curve passage
is not used to add spine coaching. Different accepted stance descriptions remain
variation-aware rather than creating a pooled universal width target. Cached ASR
can contain transcription errors; these source excerpts were not re-listened to
in this cycle. Source identities, hashes and excerpt times are in
`benchmarks/training-runs/2026-11-09/coaching-dictionary-v1/`.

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
