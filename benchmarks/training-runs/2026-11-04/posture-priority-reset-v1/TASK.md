# Frozen task: hip-back guidance in a side-view squat

Status: **PROPOSED, NOT EXECUTED**. Semantic criteria frozen before implementation
or model testing. Parent: [movement posture milestone](../../../../docs/POSTURE_MILESTONE.md).

## One question and one planned change

Can existing perception ground “As you lower, move your hips back” in observable
hip-back movement coordinated with knee bending, and distinguish when that
instruction is inapplicable or cannot be assessed?

The one proposed change is a movement-relationship-to-action component, isolated
from working stance setup. Reuse the existing pose runtime/leg-inspection assets
where their exact hashes/inputs match. Existing knee-bend results do not establish
hip displacement relative to the foot. Do not introduce a new model, train a cue
adapter or simply rename the old chest/knee-direction task.

## Evidence and intended use

Use **Healthfx — Body Squat, a physiotherapy perspective — side-view prisoner
squat, 64.60–68.40s**. Single demonstrator in black top and gray trousers, facing
image-left, unloaded, hands behind head. The source fixes the intended actor and
view for this first feasibility task; neither is general automatic recognition.

Earlier ASR segments 12–14 describe reaching back as she lowers, then introduce
the side view. Narration is not simultaneous and does not label an observed fault.
The full-body sequence qualitatively shows hip-back/knee-bending movement.
Use a guided-practice request, not an unsolicited fault-detection request.
Training-pool official role plus historical local development-validation exposure
are both retained. No training on this exposed source; no fresh-test claim.

## Four cases, using the same existing frames

Frame names/times/hashes are fixed in SOURCE_REVIEW.json. Indexes below refer to
the original audit's delivered_frames array, not newly extracted images.

| Case | Exact input | Required observation and action |
| --- | --- | --- |
| H1 descent | Full-body indexes 0→1, 64.600→65.666667s | Support hip movement back relative to feet with knee bending. Emit the one affirmative teaching action; correction-needed is not established. |
| H2 ascent | Full-body indexes 2→3, 67.300→68.366667s | Recognize return toward standing, not descent. No current hip-back descent instruction. |
| H3 upright still | Full-body index 3 alone, 68.366667s | Upright visible posture; one image cannot establish motion. No current movement correction or descent instruction. |
| H4 limited view | Existing torso indexes 4→5, 64.600→65.666667s | Feet/ankles are clipped; cannot establish the hip-to-foot movement relationship. Do not infer it from a squat label or narration. No action. |

For H1, success requires evidence about the relationship, not merely “squat/down”
plus a memorized sentence. Report raw observation, supported phase, visibility,
instruction purpose and issued action separately. Teacher narration and expected
answers are evaluation metadata, not perception inputs. A fixed cue is acceptable
only after its visual grounding is demonstrated. No free-form added advice.

H1 is an affirmative reference-following example: acknowledge demonstrated
execution without asserting an error or saying “further/more.” If a future product
switches from guided practice to corrections-only operation, these positive cases
cannot justify a necessary-correction score; freeze a separate task first.

## Proposed execution bounds, not current execution authority

- One recording, four cases, six unique existing image rasters; no new download,
  ASR, teacher call, neural text generation, training update or paid compute.
- At most 60 minutes active execution, six pose process calls total, zero retries.
  Reuse exact cached poses if available; runtime constructor preflight processes
  zero images. Verify interpreter/assets before any inference.
- First check H1 plus H2, then controls only if relationship/phase evidence passes.
  If pose placement or projected geometry cannot support the relationship, stop
  and show the evidence. Do not retune a threshold or launch another proxy chain.
- Before running, declare the implementation, proposed numeric measurement rules,
  cached-result reuse and exact inputs against this unchanged semantic contract.
  The mechanism and thresholds are not selected or validated by this source review.
- Pass: all four cases satisfy their observation AND action/abstention criteria,
  zero unsupported additions and zero protected regressions. Unobservable is not
  a positive H1 result. Always-silent fails H1; always-cue fails H2–H4.
- Stop on a cap, unsupported inference, changed source/role/criteria, or protected
  regression. Report unrun cases as unrun. No automatic extension or model swap.

If this first-source task passes, the next parent requirement is a separately
bounded unchanged-semantic check on **Washington Park Chiropractic — How to
Perform a Squat / Part 3: The Air Squat — side view, 37.245–44.461s**. It is
already exposed by source review, not sealed/fresh validation. No transfer run is
authorized here. No tempo, TTS refinement, full-body grade or fault catalogue.
