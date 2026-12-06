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

## Response-aware delivery: technique-response-v1

The original18-phrase dictionary and its six performance conditions stay intact.
`technique_language.py` adds state-conditioned paraphrases on supported actions;
`technique_session.py` tracks evidence and acknowledged delivery. The combined
catalogue has34 distinct phrases (16 additional unique strings), not34 different
validated posture faults. See `LANGUAGE_INVENTORY.json` in the cycle report.

| Evidence/history | Delivery example | Required limit |
| --- | --- | --- |
| Selected stance too wide | Bring your feet a little closer together. | Compatible selected target; real overwide correction remains unvalidated. |
| Clear partial progress, still narrow | Better. Move your feet slightly wider. | Comparable measurements/reference; prior adjustment actually played. |
| Unchanged on a later attempt | Step your feet a little wider. / Widen your stance a little. | Response time elapsed; actual playback history; bounded reminders. |
| Supported stance adjustment confirmed | That's it. Keep your feet there. | Distinct admitted confirming evidence, not a missing-landmark assumption. |
| Narrow stance recurs | Step your feet a little wider again. | Supported fresh placement evidence; never ankle-coordinate jitter alone. |
| Stance overshoots wide | Bring your feet a little closer together. | Explicit supported opposite action, not vague less alone. |
| Hips improve, still need backward movement | Better. Move your hips back a little more. | Comparable lowering windows; not different phases/anchors/people. |
| Hip reminders | Sit your hips back as you lower. / Hips back as you go down. | Existing sourced direction; no learned upper or move-forward cue. |
| Torso improves, still beyond compatible region | Better. Lift your chest slightly more. | Stable compatible reference basis; not spinal rounding. |
| Torso reminders | Bring your chest up a little. / Raise your chest a little. | Supported chest-lift direction only. |
| Torso recurrence | Chest up a little on this one. | Current supported need, not a fabricated chest-dropping diagnosis. |

Gemini3.8FlashHigh reviewed initial/revised timelines and timestamped source
frames. Adopted/rejected findings are recorded in the cycle's review/ADJUDICATION.md.
Paraphrase approval does not expand accepted posture measurements. Unsupported
reverse hips/torso directions stay an explicit internal coverage gap.

### Live torso correction

The live coach says: “As you squat, lift your chest and keep it facing forward.”
This is a directional paraphrase of the existing Emily and chest-up instruction
sources. It applies only to the established forward-inclination comparison, not a
measurement of spinal curvature. It does not prescribe a fixed upright angle; a
normal squat can have a forward-inclined torso. The historical reference model,
prior review videos, and their original wording remain unchanged.

### Excessive forward lean from the front (experimental)

Trainers call the chest dropping toward the knees "excessive forward lean". In
NASM's overhead squat assessment it is a side-view checkpoint, listed apart from
low-back arching and rounding ([NASM](https://www.nasm.org/resource-center/blog/training/how-to-perform-an-overhead-squat-assessment-osa)).
The Cooper Institute describes the same pattern as excessive torso lean
([Cooper Institute](https://www.cooperinstitute.org/blog/correcting-the-excess-forward-lean-during-the-squat)).
"Keep your back straight" usually refers to spinal position, which these
landmarks cannot measure, so the live coach keeps the chest-lift cue above.

When the person faces the camera, the side-view reference comparison cannot
run. An experimental check compares the on-screen shoulder-to-hip height at
squat depth (hips lowered at least 20% of the standing shoulder-to-knee height)
with the same person's standing height in that camera view. Two frames below
0.45 of standing give the chest-lift cue. A rep that stays at 0.60 or more at
depth, with no lean frame, clears it when the person stands again. A sideways
lean, a turn, a blurred frame or missing shoulders or hips give no judgement.
The turn check also applies at depth: a person who faced the camera while
standing and then turns toward an oblique view at depth narrows their shoulders
on screen, and the torso height in that turned view is not comparable with the
front-facing standing height. Shoulders narrower than 0.45 of the standing
torso height give no judgement and restart the two-frame lean count.
The limits come from one live session and one recorded video. In the 6 December
2026 session, the two reps with the most pronounced lean fell to about 0.3 of
standing height or below, three other reps stayed at 0.57 or more and one
reached 0.55; only the first lean rep reached squat depth and received the cue
in a replay of that session's logged landmarks. Replaying a recorded trainer's
front-view squats gave no cue. These are not a validated population boundary.
Use a side view for the supported torso comparison.
