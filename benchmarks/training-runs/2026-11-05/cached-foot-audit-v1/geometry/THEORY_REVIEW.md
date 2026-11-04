# Projected foot-fan diagnostic: meaning before values

## Legitimate descriptive quantity

Convert normalized image coordinates to delivered pixels separately:
`p=(x*width,y*height)`. Let `H` be the Euclidean distance between heel29/30 and `T`
the distance between foot-index31/32. The proposed `(T-H)/H`, when `H>0`, describes
relative separation of two pairs of projected endpoints. It is a projected fan
descriptor, not either foot's individual yaw or a correct/incorrect posture test.

MediaPipe documents normalized x/y against image width/height separately and world
coordinates with a hip-centred origin. Visibility describes likelihood of a visible
landmark; it is not a calibrated foot-angle error. [Official legacy output definitions](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md#output).
Its enum calls29/30 heels and31/32 foot indexes; these are model landmarks, not
measured shoe outlines or pressure contacts. [Official landmark enum](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/python/solutions/pose.py#L51).

Use the actual delivered raster/aspect convention, not unscaled normalized x/y
distances. Preserve inverse resize/padding transforms when displaying a different
raster. Screen mirroring or a camera-roll rotation preserves Euclidean distances,
but anisotropic resizing does not. No extra model, calibration or pose is added.

## Why positive fan cannot prove outward correctness

For an orthographic projection, identical parallel foot vectors translate both
heels equally, so toe and heel separation are equal. Under perspective that no
longer follows. Consider heels at the same camera depth, with equal parallel
feet extending toward the camera. Their toes are closer and therefore their
projected separation is larger even though the feet are parallel. Thus positive
gap can arise without outward yaw, including with perfect endpoint locations.
Perspective can also outweigh a small true convergence.

Unequal foot depth, camera/body yaw, different foot lengths, occlusion, small
heel span and landmark-placement error further limit interpretation. A positive
combined spread does not prove that both individual feet point outward: one foot
can dominate it. A negative or overlapping result does not diagnose a fault.
Near-zero heel span makes the ratio unstable or undefined. Explicitly retain such
limits; do not turn them into new coaching labels.

## Sensitivity language

Four image endpoints have eight coordinates. The256combinations of independently
adding/subtracting one delivered pixel give a finite corner-sensitivity check.
It is a heuristic chosen for this diagnostic, not calibrated detector uncertainty.
Passing every corner should be named **corner-stable projected fan**, not proof
of correctness or certified stability over every possible point in a continuous
plus/minus-one-pixel box. Norm differences can have extrema between the sampled
corners. Do not change this check after viewing the results.

## Prospective result meaning

The39existing positive-labelled foot observations can test whether this descriptor
matches their displayed projected pattern and remains corner-stable. They cannot
establish specificity, individual-foot yaw accuracy, safety, a universal reference
range or real correction discrimination. All original22XHIT failures and17FITTR
positives remain historical. No policy promotion follows from a diagnostic pass.

The proposed raw-sign states stay internal descriptive states. The incumbent
foot-coaching rule is unchanged; a new outward correction or affirmation is not
authorized by this metric. Root must freeze the exact contract before values run.
