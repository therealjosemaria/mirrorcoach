# Cached foot audit: stable projected signal, no coaching replacement

Three workers separated exact pixel/landmark alignment, feature geometry and
preservation. Root froze the criteria before numerical tests and implemented one
isolated image descriptor. All work used existing XHIT/FITTR inputs; no new pose
calls, training, source acquisition or inspection of the five remaining sources.

## What the pixels support

Six exact decoded model-input frames were bound to their original frame index,
native source timestamp, video hash and cached landmarks. Lossless PNG/RGB
round-trip checks pass. Independent expectations were frozen before the new
descriptor outputs. Heel29/30-to-toe31/32 axes look qualitatively plausible on
the intended shoes in all six samples. One FITTR axis is foreshortened. This
does not establish exact heel anatomy, calibrated floor-plane yaw or foot pressure.
Raw images/landmarks and enlarged labelled sheets remain private; see pixels/.

## Reproducing the old sign change

The old foot function is reproduced exactly on XHIT frame0/source18.018s and
frame6/source19.185833s. Left outward component changes from−0.0593804 to+0.0504967
while the visible shoe pattern and cached2Daxes look nearly unchanged. The right
component remains positive. The original8/22affirmation,14/22unsupported-correction
result remains frozen and failed.

Eight predeclared combinations swap the raw estimated left-foot vector, up vector
and lateral vector between those two frames, recomputing the unchanged planar,
unit-vector and dot-product math. Changing the foot vector alone moves the
baseline from−0.0593804 to+0.0346650. Up-only gives−0.0583559 and lateral-only
−0.0444146. Every combination using frame0's foot vector stays negative; every
combination using frame6's foot vector is positive. The estimated foot vector
is sufficient to flip the arithmetic under either sampled body-axis choice.

This is a computational dependence result on one exposed pair, not proof of
physical foot rotation, a particular detector-error mechanism or independently
correct body axes. The hybrid vectors are not claimed to be real human poses.
See geometry/RESULTS.json and the source/convention review in THEORY_REVIEW.md.

## One frozen projected descriptor

The candidate is a pixel-space endpoint-spread descriptor:

`(distance(toe31,toe32) - distance(heel29,heel30)) / heel_span`

Image width/height restore delivered pixel coordinates separately. Existing
visibility0.6 is retained for the four foot points, with frozen10pixel heel-span
and3pixel foot-axis guards. One-pixel offsets are independently enumerated at
all256corners of the eight-coordinate box. This is a corner-sensitivity check,
not calibrated model error or a certified continuous uncertainty bound.

| Already exposed source | Observations | Nominal projected fan | Corner-stable projected fan | Nominal gap range |
| --- | ---: | ---: | ---: | ---: |
| **XHIT Daily — Exercise Tutorial - Squat**, black top/turquoise shorts |22|22|22|7.44–13.73pixels|
| **FITTR — Bodyweight Squats / Proper Form & Technique**, pink outfit/white shoes |17|17|17|14.28–28.63pixels|

**39/39pass the frozen limited descriptor criterion.** All measurements are
observable and six sampled axes have plausible visible alignment. This supports
a stable projected signal on these same positive views; it is not39independent
people, a new-source test, foot-yaw accuracy, improved coaching accuracy or a
replacement of the old14failed correction decisions. No second descriptor,
threshold fitting or changed coaching policy was tried.

## Why this is not yet a new foot-direction coach

A frozen pinhole-camera control has parallel equal3Dfoot directions, yet heel
span166.667pixels and toe span181.818pixels: a positive projected gap15.152pixels,
normalized+0.090909, caused solely by perspective. Positive image fan therefore
cannot by itself prove that both feet point outward relative to the body.
It also cannot identify which individual foot needs a correction. Real sources
already permit forward or slightly outward feet; the literal angle/wording and
the observed image pattern must not be conflated.

The counterexample prevents promotion even though the descriptive39/39test passes.
Retaining the initial old3Dclassification with continuity would retain a wrong
correction. The Evidence Continuity Principle preserves an established state;
it does not establish the first state or turn a projection into anatomical truth.
Current foot_practice and every other coaching route remain unchanged.

## Preservation, review and next decision

Exact Healthfx four-component/speech outputs, PureGym locked4/4 and original0/4,
FITTR17/17, stance continuity and the entire failed XHIT score are preserved.
All626previous file hashes, nine candidate input/code hashes, private71/22call
ledgers and the pre-existing staging index remain unchanged. No new audio was
generated. The five stopped source recordings remain untested in this cycle.

All576combined engineering tests+4subtests pass:557main plus19new geometry,
descriptor and preservation checks. Two optional skips and one pre-existing
configuration warning remain. Independent audits confirm the frozen formula,
pixel matching and honest separation of diagnostic results from coaching claims.
Actual wall time and resource counts are in VERIFICATION.json; parallel worker
active effort was not separately instrumented.

Keep the stable image descriptor as an inspection tool and the measured explanation
of the old sign flip. Do not replace the foot coach with it or broaden testing
just to accumulate more positives. The next task should define a camera/view
condition and orientation evidence that distinguish the intended trainer-supported
practice from projection effects before implementing corrective guidance. Freeze
accepted forward/slight-out variations and observable controls first. More model
training or a new batch of influencer videos is not justified by this audit alone.
The broader reliable personal-trainer objective remains open.
