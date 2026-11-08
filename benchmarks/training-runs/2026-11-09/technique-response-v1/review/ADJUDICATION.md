# Reviewer findings and decisions

Two calls total, two rounds, Gemini **3.8 Flash High** through installed AGY.
Original prompts and responses retained. Round1 text review received actual
controlled numeric cue timelines; round2 received revised timelines plus two
private PNG sheets. Neither call saw continuous video or heard audio. No Gemini
text becomes new accepted posture measurements or trainer ground truth.

## Adopted and implemented

- Distinct source-practice-preserving reminders; stop repeating the initial
  sentence verbatim. Choice follows actually acknowledged reminder playback.
- Shorter progress and recurrence; remove `Let's adjust that again` and bare
  `A little less` padding. Supported stance overshoot states the concrete reverse
  action, closer or farther apart, toward the selected compatible stance.
- Partial improvement still includes an adjustment, not a claim of completion.
- Preserve brief success acknowledgements and useful silence.
- Use2fps active visual-review overview, refine disputed transitions to4fps,
  retain sparse/1fps stable context. This is review acquisition, not a live pose
  inference frequency or trained activity detector.

## Rejected or narrowed

- `Chest dropped again` / `Hips drifted forward` needs specific movement evidence;
  a component departure alone does not establish those events. We use action
  instructions instead of inventing that diagnosis.
- A seven-word hard cap or speech completing within one squat phase is not a
  frozen user requirement. Prefer concise phrasing and measure audio duration;
  useful feedback within the ongoing exercise is accepted.
- Synthetic stance oscillation does not prove the real width band is too narrow.
  No reference or threshold was retuned from this reviewer speculation.
- Round2's thoracic extension/no-spinal-rounding claim is unsupported by these
  thumbnails and outside torso-inclination scope. Excluded.
- Descriptions such as respected curricula/physical-therapy conventions are
  reviewer characterizations, not independently checked qualifications.
- Exact sampling delays come from `sampling/RESULTS.json`, not Gemini's visual
  estimates. They describe cached proxy episodes, not human-ground-truth latency.
- The bank hash6950ba79 identifies a reference bank, not a trainer/source family.
- Off-task, person, view and attempt labels are supplied. No autonomous walking,
  lying-on-floor, disappearance or set-boundary recognition was established.

## Evidence interpretation

Gemini qualitatively corroborated narrow49/50s vs wider54.0/54.2s Healthfx setup,
PureGym hip-back lowering and Healthfx compatible torso inclination. This does
not independently calibrate pixel ratios, acceptance bands or corrective accuracy.
The prerecorded demonstrator did not hear/respond to our cue. Estimated-duration
replay queues stance affirmation at54.4s; measured Michael PCM-duration derivative
queues it at54.2s. The same evidence and messages remain unchanged.

Round2 judged revised language coherent and directional. It identified no new
critical wording issue. This is model-assisted critique; human naturalness and
live listener response remain unmeasured in this cycle.
