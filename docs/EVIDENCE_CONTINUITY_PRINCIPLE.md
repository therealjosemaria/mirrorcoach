# Evidence Continuity Principle

Adopted from Jose's clarification on 5 November 2026. This is the project's named
coaching principle, not a claim of a separately validated scientific method.

> Retain the last clearly observed state until clear evidence shows a change.
> Uncertainty alone must never become an accusation of poor form.

## Application

- Establish a state from clear evidence for the intended person and exercise.
- Retain an established state during brief occlusion or unreliable detection when
  that property is expected to persist in the same continuous exercise context.
- Change the assessment only when clear evidence supports the change. Missing
  visibility, a missing landmark or detection jitter alone does not establish one.
- Give a specific correction only when visible evidence supports the needed
  adjustment. Missing evidence alone warrants neither correction nor a new claim
  that an unobserved action was performed correctly.
- If no state was established, wait for clear evidence without inventing an
  affirmation or correction. This adds no third spoken coaching category.
- Reassess after actual repositioning, a person change, a recording cut, a new
  setup, or a view/context change that invalidates the previous measurement.
  Continuity is not indefinite certainty after observation context has been lost.

## Squat stance example

Foot placement is established during setup and is expected to remain planted
through repetitions of that set. If clear setup evidence supports the selected
reference-relative adjustment, say: "Move your feet a little farther apart."
Once a suitable adjustment is observed and confirmed, say: "Good. Keep your feet
at that width." Retain that assessment through the set unless actual foot
repositioning is observed; do not issue fresh widening cues just because estimated
ankle coordinates or the ankle-to-shoulder ratio fluctuate.

Stable physical placement does not require identical estimated pixel coordinates.
Keep raw geometry, retained placement state and spoken output distinct. A retained
state is not a fresh visible measurement or proof of every-frame correctness.

Apply this principle to the property being assessed: a stable stance does not
establish foot pressure, spinal shape or correct posture elsewhere. Hips, knees
and torso are expected to move during a squat; do not freeze their setup positions
or infer an unseen movement from stance continuity.

## Implementation boundary

The bounded `stance-continuity-v1` state policy now implements this rule using
supplied clear-evidence events. Its real Healthfx replay preserves setup advice,
retains confirmed stance and resets at the observed turn; synthetic controls cover
missing observations and subsequent confirmed narrowing. Automatic detection of
foot repositioning, view/person changes and clear assessment evidence is not
implemented or validated by that test. No thresholds, model weights, source media
or historical per-frame flags/scores changed. See the
[actual results](../benchmarks/training-runs/2026-11-05/stance-continuity-v1/RESULTS.md).
