# Current squat components: spine head executes; back coaching still open

Preselected bodyweight squat only: stance width, foot direction, hip positioning
and back posture. Two English outcomes: specific affirmation or sourced-practice
adjustment. No tempo, glasses, counts or exercise recognition. Feet/hips assess
current practice without a runtime trainer target image.

[Latest actual spine result](../benchmarks/training-runs/2026-11-04/spine-head-probe-v1/RESULTS.md):
the pretrained HMR2.0b backbone/head now executes locally on the two existing
Healthfx higher/lowered images. Exactly two forwards, no retries or training.
All three predicted local spine rotations are finite/proper; weights unchanged.
CPU forwards 8.97/6.37s, peak RSS 2.82GB. Seven helper tests and 494 repository
tests plus four subtests pass; two optional skips and the existing warning.

This closes a runtime feasibility question. It does **not** establish visible
back curvature, intermediate-point localization, straight/rounded accuracy or
professional back coaching. Rig rotation magnitudes are not physical lumbar
angles; both inputs are positive demonstrations, not shape contrast labels.

Current status:

- **Stance:** selected offline two-outcome milestone preserved.
- **Hips:** two real following windows affirmed; adjustment tested synthetically.
  Real not-following accuracy remains unmeasured.
- **Feet:** Form First and woman-only Runna crop affirmed. Original wrong-person
  stop and Navy unrun remain frozen. Real adjustment accuracy remains unmeasured.
- **Back:** successful head-only measurement mechanism; useful coaching unmeasured.
  No body model, anatomical spine coordinates or curvature validation.

Remaining back measurement decision: full rig-joint coordinates require the
separately licensed neutral SMPL asset through its official access flow. No terms
were accepted or that asset downloaded. Credit alone does not grant access/use.
After authorized access, a bounded visible-shape test would still be needed;
body-model points are inferred internal joints, not observed vertebrae. A separate
rotation-specific evaluation is an alternative but has not been defined or run.
Do not invent spine points by interpolation or threshold these two positive
estimates into back advice. No automatic additional calls, training, body-asset
download or old rejected-branch restart follows. Preserve completed/partial
components while resolving this one measurement gap.
