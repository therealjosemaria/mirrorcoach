# Conditions for identifiable individual foot yaw

## Sufficient geometry, not a camera-view label

Individual foot yaw in a ground/body frame is identifiable if the image endpoints
can be independently mapped into a Euclidean metric plane and the body frame is
known in that same plane. Uniform overall scale does not affect angles; arbitrary
projective or anisotropic distortion does. A visually front-facing camera or an
uncalibrated bird's-eye warp is not sufficient.

Required conditions:

1. Independently validated metric plane rectification, including lens treatment,
   plane definition and supporting calibration provenance.
2. The measured heel and foot-index endpoints are independently known to lie on
   that plane, or a validated height/3D model supplies their correct ray intersection.
   MediaPipe landmark names or visible shoes do not establish floor contact.
3. An independently defined body-forward direction and body-left direction in
   the same Euclidean plane. Foot spread itself cannot define its own correctness
   reference; a shoulder projection is not automatically a ground-plane body axis.
4. Verified left/right endpoint identity and nondegenerate forward-facing foot axes.
5. Matching camera/image context: camera and lens state, image size, crop, resize,
   rotation, mirroring and any stabilization/view changes. Transform metadata must
   match the delivered pixel coordinates.
6. A validated uncertainty bound including endpoint localization, plane/calibration,
   height, lens and body-axis uncertainty. A nominal positive angle alone is not
   robust evidence of outward yaw when its interval includes zero.

OpenCV explains homography as a mapping between planes and relates metric object
coordinates to image projection for a planar object. It does not make arbitrary
shoe endpoints ground-plane points. [Official OpenCV homography tutorial](https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html).
MediaPipe documents normalized image x/y and inferred hip-centred world outputs;
visibility is a visibility likelihood, not a calibrated yaw-error guarantee.
[Official MediaPipe output definitions](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md#output).

## Proposed isolated API

`recover_yaw(heel_px, foot_index_px, side, context, frame_context_id)` returns either
an internal measurement with signed/outward yaw and an uncertainty interval, or a
specific rejection reason. It never chooses trainer words or alters foot_practice.

Apply the supplied image-to-metric-plane homography, divide homogeneous coordinates
and form `v=foot_index_ground-heel_ground`. With independently validated orthonormal
body-forward `F` and body-left `L`, compute `atan2(v·L,v·F)`. That sign is outward
for the left foot and negated for the right foot. Preserve frame handedness and
identity; don't silently infer them from a mirrored image.

The first helper supports **verified planar endpoints only**. Unknown height,
uncorrected geometry or absent conditions reject. It does not implement a height
model, calibrate a real camera, authenticate provenance or automatically determine
body orientation. Validation flags and provenance references remain explicit caller
assertions that need independent evidence; a flag alone does not create that evidence.

## Prospective controls and limits

After root freezes the contract, use six synthetic known-plane controls: front and
oblique cameras, each with parallel,15degreeoutward and15degreeinward feet. Recover
their independently known angles within1e-8degrees; never call parallel feet outward.
Missing/incorrect context must reject. Retain the existing parallel-feet perspective
counterexample to show why raw image fan alone is insufficient.

These tests can establish that conditional geometric arithmetic works when its
premises are supplied correctly. They cannot validate real XHIT/FITTR calibration,
shoe height, body-forward estimates or coaching accuracy. Missing real premises
must remain a named coverage gap. No training, source acquisition or coaching-rule
promotion follows from a synthetic pass.
