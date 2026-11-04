# Hip-back teaching: first-source task passes 4/4

Source: **Healthfx — Body Squat, a physiotherapy perspective — side-view prisoner
squat, 64.60–68.40 source seconds**, t_QsjDtqHN4. User approved execution after
the source review. No new source, training, text-model call or threshold revision.

## Actual outputs

| Frozen case | Observed/predicted relationship | Issued instruction | Result |
| --- | --- | --- | --- |
| H1, 64.600→65.666667s | Descent; hips back relative to ankle while knee bends | “As you lower, move your hips back.” | Pass |
| H2, 67.300→68.366667s | Ascent; hips returning forward | None | Pass |
| H3, 68.366667s still | Upright visible; motion not established from one image | None | Pass |
| H4, existing 64.600→65.666667s clipped torso views | Hip-to-foot relationship cannot be assessed | None; cannot-assess state | Pass |

H1's projected evidence: hip down 20.54 native pixels, hip back relative to ankle
9.78 pixels, internal knee angle decreased 59.16 degrees. H2 reverses direction:
hip up 25.16 pixels, relative hip forward 21.26 pixels, angle increased 84.99
degrees. These are model-derived image measurements, not calibrated anatomical
angles or a clinical form target. Full numeric outputs remain in motion-results.json.
The words come from an explicit fixed instruction library after visual grounding,
not a newly trained generative coach. Correction-needed remains unknown/null:
H1 is affirmative guided practice, not an assertion the demonstrator is faulty.

## Execution and safeguards

Added an isolated hip-relative-ankle/knee-bending component; stance code/defaults
unchanged. Locked the prior foreground model-left chain (23/25/27 plus heel29,
toe31), native384×192 inputs, image-left facing and guided-practice context.
Declared visibility0.8,2-pixel boundary margin,10-pixel minimum leg segments,
3-pixel movement,10-degree bend change and150-degree upright-still rule before
new inference or numeric inspection of cached hip positions. These are test
observability/direction rules, not recommended exercise-form thresholds.

Existing MediaPipe0.10.21 Full and detector hashes match the previous contract.
Constructor-only preflight succeeded with zero process calls. Reused two exact
image/config/model cached poses at64.600/67.300s; whole historical dependency
environment equivalence is not claimed. Made two new full-body detections, then
reviewed all four overlays before the two clipped-view detections. Four new calls
total, two exact cached poses, zero retries. No crop/model/configuration retuning.

All full-body overlays plausibly follow the same visible foreground leg. Both
limited views clip required foot points at/beyond the image boundary; refusal is
visually appropriate. Model-labelled side is not independent anatomical truth;
no continuous tracking or pixel-error calibration is established. Preserve the
runtime's NORM_RECT/IMAGE_DIMENSIONS precision warning and feedback-manager notices.

## Evidence, cost and preservation

- Semantic task/source/parent hashes unchanged. PLAN.json and CODE_LOCK.json
  freeze implementation and rules before testing. POSE_EVIDENCE.json records
  selected raw points, complete-record hashes, measurements and overlay hashes.
  Full33-point records and overlays remain in ignored Mac storage; no new Pi
  backup is claimed. Restore source frames from the existing checked packet using
  the previous SOURCE_REVIEW.json. No weights or source images are in Git.
- 431 engineering tests and four subtests pass; two optional skips, one existing
  pytest configuration warning. Nine new tests cover phase/control behavior,
  image translation/facing, insufficient visibility and a knee-bend-only decoy.
  Actual preflight/motion/control execution verifies the bounded runner as well.
- Four new pose calls, zero student/teacher text generations, zero updates,
  acquisitions, installations or paid compute. Evaluation/review record made
  443.30 seconds after the declared start; publication/checks follow separately
  within the same60-minute ceiling. SUMMARY.json carries exact UTC timestamps.
- Existing stance implementation and its completed records remain byte-identical
  to their protected hashes. No shared weights or production defaults changed.
  Old training branches remain rejected; no regression is hidden by score swaps.
- Git fetch and process listing were sandbox-blocked; no duplicate job was
  started. GitHub connector verified private destination/current remote head;
  fresh exclusive attempt files prevent repeated stages. Unrelated index/work
  preserved; scoped connector publication avoids staging it.

## Parent status and methodology review

**Child PASS; parent OPEN.** This is one useful image-grounded teaching event plus
three controls on one exposed recording. Source-fixed person/view/variation and
the stated task limit the claim. It does not establish general posture accuracy,
necessary corrections, a whole-squat grade, mirror/head-motion robustness, tempo,
audible latency, injury prevention or an integrated live personal trainer.

Keep: exact cache reuse, early relationship/overlay check before remaining calls,
one specific source-grounded action, frozen controls and strict preservation.
These avoided redundant detections and new training for a behavior the existing
pose model could support here. A positive result does not prove every-cycle or
exponential methodological improvement. The task still relies on fixed side view
and qualitative landmark acceptance; transfer is the next uncertainty.

Next proposal: one bounded unchanged-rule check on the existing Washington Park
Chiropractic side-view air-squat recording, with exact frames/cases admitted before
execution. No training, model swap, source acquisition, speed pivot or next run is
automatically authorized. Preserve this result while testing transfer, rather than
expand the list of coaching themes or call the parent finished.
