# Hip-back practice: two real following windows affirmed; correction accuracy unmeasured

User clarified that trainer instructions define a practice and the current person
is assessed against it. A separate runtime trainer image/same-person target pair
is not required. Exercise context is explicitly selected bodyweight squat.

## Actual new outputs

| Current source window | Visible cached evidence | Output |
| --- | --- | --- |
| Healthfx — Body Squat, a physiotherapy perspective — side view;64.600–65.666667s |hip back9.7824pixels;knee bend59.1592degrees|Good. Your hips are moving back as you lower.|
| Washington Park Chiropractic — Air Squat — side view;37.245125–39.665125s|hip back14.5688pixels;knee bend31.0802degrees|Good. Your hips are moving back as you lower.|

Both2real following examples pass the new affirmation task. The baseline's legacy
route gave a practice reminder for Healthfx and no message for Washington,so
neither supplied the requested specific affirmation. Baseline0/2 to2/2 here refers
to the NEW affirmation task,not regrading historical coaching or pose accuracy.

Two explicitly synthetic measurement controls (zero hip-back and forward hip
change while knee bending) select **"As you lower, move your hips back."**
Those2controls test branch mechanics only;real nonfollowing correction accuracy
is **UNMEASURED**,not2/2. No catalogue of faults,paired demonstration or manual
reviewer/timestamp prerequisite is imposed.

## Method and limits

Source support is the existing HealthfxASR54.52–60.20s and WashingtonASR21.08–
24.56s receipts in hip-position-plan-v2/PLAN.json. ASR was not independently heard
and presenter qualifications are unverified. Existing official source roles and
exposures remain unchanged;these are exposed positives,not fresh validation.

Reuse original23/25/27/29/31chain and exact cached raw coordinates,visibility
and image/segment checks. The new isolated criterion uses observed knee bending
of at least10degrees (old observation threshold) and the SIGN of hip-relative-
ankle displacement under explicit facing. Positive backward displacement yields
affirmation;zero/forward yields the practice suggestion. Zero is a mathematical
direction boundary,not optimized clinical target or calibrated tracker-noise band.
Small noisy motion and real nonfollowing decisions remain unvalidated. A short
current temporal window is needed for movement;there is no trainer target image.

No hip-down phase condition or strict speech-delivery timing gate is added.
Washington's old strict-gate W1FAIL and W2UNRUN stay unchanged in their own task.
These sparse admitted endpoints do not prove uninterrupted descent or establish
a general phase recognizer. Still/ascent inputs are excluded from this motion
assessment;the two coaching outputs remain affirmation and adjustment. No spinal,
safety,injury,full-squat correctness or live integration claim.

Four cached raw poses remeasured to exactly reproduce prior measurements.
**Zero new image/model calls,zero training/downloads/retuning of old code.**
Nine new mechanism tests and the actual cached replay verify this implementation;
full-suite result is recorded in the consolidated cycle receipt.

## Decision

Keep the new source-grounded affirmation capability and original stance/hip files.
The hip component is PARTIAL,not the second completed two-outcome milestone.
Next evaluation needs one clearly supported current not-following window;it need
not share a person or source with a positive example. No new model/training is
justified by this partial pass alone. No automatic further experiment runs.
