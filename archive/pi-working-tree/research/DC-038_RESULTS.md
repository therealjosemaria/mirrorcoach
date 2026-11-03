# DC-038 — richer component features now run on the Pi

Implemented optional `mirrorcoach/articulated_pose.py`, `scripts/articulated_pose_feasibility.py`, and nine synthetic mechanics/output-safety checks in `tests/test_articulated_pose.py`, only in this isolated Pi workspace. The original Mac tree, verified archive, existing Pi project and production defaults are unchanged.

Six separately typed groups expose36dimensions from existing33landmark inputs: torso/pelvis axis angles; torso/thigh coordination; pelvis-centered scale-normalized joint offsets retaining camera axes; stance/knee spans; shank/heel-toe direction angles; and elbow angles. Visibility, image bounds, finite values and nondegenerate geometry gate each component independently. Estimated segment lengths remain diagnostics. Mixed-unit groups are NOT collapsed into a global quality score. These are monocular observables, not clinical ankle/spine/pressure/load measurements.

## Tested development coverage

992cached frames from four previously inspected development recordings; no new pose inference, fit or w12/w18 use. Source/extractor/cache hashes checked. Each saved NumPy array reloaded with exact equality (including invalid-mask NaNs).

| Source | Frames | Core torso/leg groups | Foot-direction frames | Complete supported foot cycles | Complete supported elbow cycles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Marine |224|224/224|224/224|4/4|0/4|
| w16 |384|384/384|35/384|0/10|10/10|
| w02 |192|192/192|192/192|5/5|5/5|
| w19 |192|192/192|192/192|6/6|4/6|

All25development cycles support core torso/pelvis/thigh/normalized-offset/span groups; only15/25support complete foot-component trajectories. Whole-cycle support requires every used/interpolation-bracketing frame to be valid, not just a few confident anchors. Marine elbow frames146/224 and w19elbow190/192 demonstrate why frame-level fractions do not establish full-cycle support. No missing component is filled or treated as correct.

## Actual Pi verification

56relevant portable tests pass in0.29s (47migrated reference/decision tests plus9new feature/safety checks). The existing unknown pytest-option warning persists. Numeric controls establish translation/uniform-scale invariance, rigid-rotation invariance of pairwise angles/spans, intentional retention of camera orientation in coordinate offsets, retained bend excursion, component-local missing-toe/wrist abstention and invalid/degenerate-input rejection. These fixtures do not label technique or establish coaching accuracy.

Raspberry Pi5 ARM64, Python3.13.5, NumPy2.2.4, existing environment only. Geometric transform0.012864s; total cache/hash/load/derivative run0.145750s; peak process RSS35,864,576bytes. New feature/support derivatives362,809bytes. Historical pose inference is excluded from these timings. Coverage matches the prior Mac in-memory check, but no bitwise cross-platform feature-value claim is made.

The new runner enforces outputs under this workspace `runs/` when the migration mapping is present, rejecting paths that resolve through the archived-data link. Saved source manifests/banks and DC036validation remain unchanged. New outputs: `runs/DC-038/feature-pilot/{summary.json,cycle-component-support.json,*-features.npz}`. Test log: `runs/migration/articulated-final-tests.txt`.

Reproduce from this workspace with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$PWD /home/jmos0905/meta_pt/.venv/bin/python -m scripts.articulated_pose_feasibility --root $PWD --output-dir $PWD/runs/DC-038/<new-run>`; existing output is refused. No new install, model/media download, optimizer, paid compute, external upload, live integration or source deletion.

## Capability and keep/change/stop

Keep component-local evidence masks and separate units. This removes the representational assumption that valid knee/hip angles imply visible feet or arms. Change future reference learning to use only components/phases actually supported by positive examples; preserve provisional quality tiers and source/person grouping. Stop applying foot-reference coaching from w16s clipped/unsupported foot trajectory or converting these observables into a universal correctness verdict. Pose depth/camera errors, noisy segment lengths, gravity/floor calibration and action usefulness remain unresolved.

This is working feature extraction and evidence support, NOT a trained general anatomical coach. No normalization can repair an incorrect pose estimate. Future component reference fitting/validation is separate; no new global anomaly threshold was selected here. Mac deletion remains a separate pending permission; migration and compatible Pi work are complete.
