# Independent source-pixel stance evidence

Prepared for the authorized stance-continuity implementation, before inspecting
candidate policy outputs. No candidate execution or coaching-quality pass is
claimed by this record. New model calls and training updates: **zero**.

Source: **Healthfx — Body Squat, a physiotherapy perspective**, `t_QsjDtqHN4`,
existing training-pool recording. Review reused the already prepared lossless
front packet and existing full-body contact sheets. Adjacent turn context through
64.8s was visible on the existing sheet; the labelled stance task ends at63.2s.
All73front packet frames match their saved source-pixel hashes. An enlarged,
labelled contact sheet displays24selected shoe crops, in private storage.

## Frozen expectations

| Source time | Visible evidence | Expected policy behavior |
| --- | --- | --- |
|49.0–50.0s|Shoes close together, narrower than selected later setup|Preserve the supported initial widening suggestion|
|50.0–52.0s|Feet reposition outward in stages; first sampled change50.2s, clearly widened by52.0s|Invalidate the old placement assessment and reacquire|
|52.0–54.4s|Widened shoe placement persists; raw ratio is inconsistent|Avoid fresh widening from the ratio alone; original numeric confirmation remains54.4s|
|54.4–62.6s|Shoes retain widened floor placement while knees/torso move|Retain the confirmed stance through raw estimate changes|
|62.8–63.2s|Image-right shoe pivots, then image-left shoe lifts/turns|Reset from62.8s; reassess after the turn|

Of the eight disputed in-rep raw flags, **seven have no visible shoe relocation**.
Three (53.4/53.6/53.8s) precede the frozen54.4s confirmation and therefore test
reacquisition behavior, not retention of an already-confirmed matching state.
Four (58.4/58.6/58.8/59.2s) specifically test retention after confirmation.
The eighth (62.8s) is a genuine pivot/turn and must not be relabelled as jitter.
Boundaries are sampled visual brackets, not calibrated foot-motion timestamps.

The setup movement and turn provide real change signals. A new narrowing after
confirmation and temporary occlusion are **not present** in this admitted section;
their behavior must be tested as separately labelled synthetic policy controls.
No real-example accuracy should be claimed for those synthetic cases.

## Interpretation limits

The candidate consumes supplied reviewed change/context signals. A replay can test
state-management semantics but does not validate an automatic foot-motion detector,
unknown-context inference or an integrated live coach. Raw measurements and old
per-frame criterion-match rates remain preserved, not rescored to100percent.

The previous V2 video already spoke only the supported setup correction followed
by affirmations. No late disputed widening cue was delivered there. A new retained
state can improve interpretation/protection without demonstrating a reduction in
previously delivered false speech. Keep that denominator honest.

## Verification

`make_review.py` checks packet length, all73pixel hashes, requested timestamps and
contact-sheet dimensions. Its actual run succeeded in the existing Pillow image
environment. `ANNOTATION_VERIFICATION.json` checks eight unique cases, the3/4/1
split, private image hash and four unchanged parent records. Media stays private;
only code, labels and compact verification records are intended for Git.
