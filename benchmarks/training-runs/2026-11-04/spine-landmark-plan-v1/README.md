# Spine-landmark feasibility: candidate found,probe not ready

HMR2.0b / 4D-Humans is an image estimator with a learned SMPL pose head. Its
inferred body pose includes spine1/spine2/spine3 rotations;these are not midpoint
interpolations between shoulder and hip. Exact code revision:
`efe18deff163b29dff87ddbd575fa29b716a356c`.

Important extraction detail:the official HMR2 wrapper remaps base joints to an
OpenPose-style set. A future minimal runner must retain the underlying SMPLLayer
joint output before that remap. Global SMPL indices3/6/9 correspond to spine1/2/3;
0is pelvis and12neck. These are coarse internal rig joints,not measured vertebrae
or surface points at prescribed waist/rib locations. Changing their segment angles
may reveal inferred articulation,but does not establish actual spinal curvature.

## Local readiness

System Python has torch2.11.0 and NumPy2.3.4. Checked repository/MLX environments
lack torch/smplx/hmr2. System also lacks hmr2/smplx/Lightning/timm/yacs/pyrender;
no4DHumans cache or neutral SMPL model was found in the bounded known-location
check. A full personal-file search was not made. Existing Mac architecture is
arm64;current physical-RAM read was sandbox-blocked. Project context16GiB is not
a fresh hardware measurement. Disk check showed21GiB available.

Official demo has CPU fallback. CPU loading/inference and Apple MPS compatibility
have NOT been tested here. Backbone dimensions imply roughly0.63Bparameters and
about2.5GB fp32 backbone weights alone. A4–8GiB process estimate is heuristic;
full initialization may exceed it. Batch1,CPU,and no mesh renderer/detector are
the lowest-complexity proposed first probe,not an already-working Mac recipe.

## Actual gates

1. HMR2 repository software is MIT;neutral SMPL is separately licensed and requires
provider registration/licence review. No account,acceptance,download or install
occurred. Checkpoint distribution/body-model terms must be settled before use.
2. Exact checkpoint and body-model hashes are unknown because assets were not
obtained. They must be frozen before inference.
3. No eligible same-person,comparable-view/pose pair has been admitted with an
independently visible back-shape difference. Existing paired-torso evidence has
zero observed-defect examples. Positive Healthfx/Hawkes images do not become
rounded-versus-straight labels merely because hips or torso inclination differ.

`EVIDENCE.json` links official sources and records checked positive-image hashes.
`PROPOSED_PROBE.json` is explicitly unready:at most2image calls and30minutes,
zero training,after all gates are satisfied. No source image is queued for inference.

The result is a feasible research candidate with unresolved setup/data gates,
not a working spine detector or a validated correct-back coaching component.
