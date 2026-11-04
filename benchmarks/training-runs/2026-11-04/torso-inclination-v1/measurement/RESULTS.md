# Cached projected torso inclination: six observations measured

Measurement only. No coaching decision, acceptable-angle cutoff, image/model
call, model construction, training, new acquisition or installation occurred.
Only this measurement folder was edited; existing spine-probe files and shared
measurement/core code were untouched.

## Existing mechanism reused

The angle is the existing `scripts/audit_squat_motion.py:features()` formula:

`degrees(atan2(shoulder_mid_x - hip_mid_x, hip_mid_y - shoulder_mid_y))`.

Shoulder midpoint uses MediaPipe indices11/12; hip midpoint23/24. Normalised x/y
are converted to pixel coordinates with the actual width and height before the
angle. Zero means the shoulder midpoint is directly above the hip midpoint;
positive signed values lean toward image-right, negative toward image-left.
Both admitted recordings face image-left, so forward-positive is the negated
signed value. A negative forward-positive value therefore means a small image-
backward inclination, not a posture fault. The directed hip-to-shoulder angle
spans−180..180degrees; it is not a clinical angle or gravity estimate.

`measure_cached.py` adds input-identity audits and inverse image-transform handling
around that existing function; it does not duplicate or replace its formula.
The inherited0.6minimum visibility is a computation/observability gate only.
It is not a coaching correctness threshold. All six inputs exceed it.

## Actual cached results

| ID | Recording | Source PTS seconds | Delivered signed degrees | Native-plane signed degrees | Native forward-positive degrees | Min required visibility |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hfull0 | Healthfx | 64.600000 | -8.135507 | -8.143353 | 8.143353 | 0.992917 |
| Hfull1 | Healthfx | 65.666667 | -27.001988 | -27.024640 | 27.024640 | 0.984967 |
| Hfull2 | Healthfx | 67.300000 | -30.021045 | -30.045301 | 30.045301 | 0.980571 |
| Hfull3 | Healthfx | 68.366667 | 2.233499 | 2.235680 | -2.235680 | 0.991137 |
| Wframe0 | Washington | 37.245125 | -2.674682 | -2.674682 | 2.674682 | 0.998497 |
| Wframe1 | Washington | 39.665125 | -19.153433 | -19.153433 | 19.153433 | 0.985367 |

These are six images from two exposed training-pool recordings, not six people,
new independent validation examples or proof that any angle is desirable.
Healthfx: **Body Squat, a physiotherapy perspective — side-view prisoner squat**.
Washington: **How to Perform a Squat / Part3: The Air Squat — side view**.
Timestamps are each recording's original source PTS; no cross-recording clock
comparison, phase timing, counting or smoothing was performed.

## Coordinate, transform and identity checks

All six raw caches are MediaPipe0.10.21Full normalised image landmarks, with
static_image_mode=True, smooth_landmarks=False, model_complexity1 and detection
confidence0.5 recorded. No smoothed/world-coordinate cache or SMPL/HMR rotation
was mixed in. z is not used in the inclination. Current model/runtime identity
was not re-tested because no new detection was requested; historical cache/model
identity is recorded and full dependency-environment equivalence is not claimed.

Healthfx uses full native640×360 images resized to341×192 then letterboxed in
384×192 with pad-left21. Recorded scales are341/640 and192/360, slightly unequal
because of integer rounding. The adapter reverses that exact crop/resize/padding
before computing the native-plane version. Maximum correction here is0.024257
 degrees. Washington's cached images are native640×360, so the transform is
identity and both reported versions match exactly. These calculations assume
square pixels in the recorded image planes; original capture pixel-aspect metadata
and physical camera calibration were not newly measured.

INPUTS.json binds source-image hashes, full private raw-pose hashes, prior plan/
evidence hashes, explicit image dimensions, transforms, model/configuration
provenance and existing formula hash. Each raw record's image hash, dimensions,
source timestamp and complete-record hash were checked before use. Required four
joints are finite and in-frame before and after native mapping; midpoint vectors
are nondegenerate. MEASUREMENTS.json contains the selected four model points,
midpoint pixels and angle outputs, not complete private33-point raw records.

Existing full-body Healthfx input frames64.6/67.3s and Washington39.665125s were
visually inspected. They show the intended single side-view demonstrators with
shoulder and hip regions available; the source packet's prior shoulder/pelvis QA
is retained. The selected point positions are consistent with those people/regions
on qualitative inspection. This is not independently calibrated anatomical joint
truth. Visibility scores are model outputs, not correctness probabilities.

## Mechanism verification and limitations

Four simple tests pass: vertical and left/right sign convention; pixel-aspect-
correct angle versus a deliberately anisotropic resize/padding; degenerate/world/
out-of-frame rejection; and preservation of the old visibility gate without
turning it into a correctness cutoff. Existing pytest configuration warning
remains. The root agent runs the full suite once after integration.

Initial direct script launch omitted PYTHONPATH and failed at import before
processing any observations. Invocation was repaired to `PYTHONPATH=.`, with no
code/input/model change. The successful cached run processed exactly six records,
zero new poses or other model calls. Input/core hashes are reverified at closure.

A shoulder–hip segment measures projected whole-torso inclination. It cannot
measure spinal rounding, neutral-spine curvature, segmental vertebral positions,
hidden bracing, load, pressure, pain, safety or injury risk. Camera roll changes
its zero and oblique/out-of-plane views change its projection. Subject proportions,
arm positions/occlusion, landmark uncertainty and sparse sampling remain limits.
No universal acceptable angle, source-relative tolerance or posture recommendation
is inferred here. Source/evaluation workers own those independent decisions.
