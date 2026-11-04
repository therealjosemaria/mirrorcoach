# Hip-position evidence plan: adjustment case not yet supported

Planning only. No pose/VLM/teacher calls,training,downloads,preprocessing or shared
file changes. Two future coaching outcomes remain affirmation or justified adjustment.
No new model/threshold is selected. Stance and historical hip scores stay unchanged.

## Existing source support

- **Healthfx — Body Squat, a physiotherapy perspective — side-view prisoner squat**:
  ASR segment13,54.52–60.20s, “and I'm reaching back with my bum as I come down.”
  Visual64.600→65.666667s supports hip-back with knee bending. Existing measured
  hip-back9.78pixels,knee-bend59.16degrees. Candidate affirmation: **“Good. Your
  hips are moving back as you lower.”** Prior actual output was teaching,not this
  affirmation;its4/4result and correction_needed=null are preserved.
- **Washington Park Chiropractic — How to Perform a Squat / Part3:The Air Squat**:
  ASR21.08–24.56s, “We're going to push our hips down and back.” Visual37.245→
  39.665s supports the movement. Old W1missed the3pixel down-phase gate despite
  hip-back14.57pixels/knee-bend31.08degrees. This is not an observed hip defect.
- **Mathew Hawkes — black top/striped trousers — low side-view squat hold**:
  ASR segment10,55.46–59.18s describes sinking hips down/backwards. Prepared
  frames58.08/59.16s are nonidentical and show a similar low held position.
  They can supply a candidate same-person reference/match. Candidate affirmation:
  **“Good. Keep your hips back in that position.”** No pose detection/evaluation
  ran on these images here. Do not call this a measured matching pass.

Source names/identities,official training_pool roles,exposure,frame hashes and
transcript receipt hashes are preserved in PLAN.json. Local frame hashes were
reverified;original Pi sources and ASR were not reread. ASR was not independently
heard and individual presenter qualifications remain unverified. No fresh-test claim.

## Exact missing case

No inspected case supports a needed **additional** hip-back adjustment at a
comparable exercise stage/variation/view. Early→lower descent is ordinary progress;
it must not become an error label. A fixed reminder to move hips back is teaching,
not proof the user needs more hip movement. Reversing images is only a perception
control. Candidate adjustment wording **“Move your hips back a little to match
this position.”** is conditional and has no admitted case yet.

Hip placement is separate from spinal posture:the signal is hip-to-foot position,
not torso lean or inferred lumbar curvature. A selected reference is not a universal
correct hip offset. Motion affirmation and static held-position matching are distinct
subtasks;the full baseline must choose/freeze its exact meaning before implementation.

## Bounded next-test proposal

First resolve that single evidence gap from the named existing sources or report
it remains absent. No inference is useful yet for a two-outcome benchmark without
both outcomes justified. Do not require more manual timestamps or a separate judge.

After a supported contrast is admitted and the exact task is separately authorized:
**25minutes,at most3new pose calls,cached evidence first,zero retries/generative
calls/training/new videos,at most the already-inspected Hawkes additional unit.**
Freeze reference/current images,expected messages and comparison semantics first.
Verify runtime with zero images;protect original outputs. Stop on the first failure
without changing thresholds or reclassifying historical results. A pass requires
all admitted outcomes correct and preserved stance/hip controls. Otherwise report
perception versus decision/wording failure explicitly;no automatic training.
