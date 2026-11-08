"""Replay two previously admitted Healthfx windows from retained raw landmarks."""

import hashlib
import json
import math
from pathlib import Path

from mirrorcoach.hip_response import assess
from mirrorcoach.locked_hip_leg import LockedHipLeg


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
RAW = ROOT / "benchmarks/private/four-component-measurement-v2/POSE_TRACE.json"
OLD = ROOT / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2"


def run():
    freeze = json.loads((OUT / "DENSE_HEALTHFX_FREEZE.json").read_text())
    protected = [RAW, OLD / "CONTRACT.json", OLD / "MEASUREMENTS.json",
                 ROOT / "mirrorcoach/hip_practice.py", ROOT / "mirrorcoach/locked_hip_leg.py"]
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    raw = {r["source_pts_seconds"]: r for r in json.loads(RAW.read_text())}
    historical = {r["source_pts_seconds"]: r for r in json.loads((OLD / "MEASUREMENTS.json").read_text())["samples"]}
    contract = json.loads((OLD / "CONTRACT.json").read_text())
    setup = raw[freeze["setup_source_seconds"]]
    locked = LockedHipLeg(setup["image_points"], setup["image_size"], contract["hip_measure_rules"])
    first = locked.setup_measurement
    observations = []
    for time, expected in zip(freeze["current_source_seconds"], freeze["expected"]):
        current = raw[time]
        assert current["view"] == setup["view"] == "side"
        assert current["image_size"] == setup["image_size"]
        assert historical[time]["rep_id"] == "S1"
        old = historical[time]["hips"]
        assert old["eligible"] is True and old["view_phase_expected"] is True
        second = locked.measure(current["image_points"], current["image_size"])
        kwargs = dict(facing="image_left", phase="lowering",
                      reference_id="Healthfx-S1-prefix-64.2", evidence_id=current["id"],
                      context_compatible=True, minimum_bend=contract["hip_minimum_bend"])
        result = assess(first, second, **kwargs)
        geometry_matches_old = math.isclose(result["value"], old["hip_back_pixels"], abs_tol=1e-9) and math.isclose(
            result["evidence"]["knee_bend_change_degrees"], old["knee_bend_change"], abs_tol=1e-9)
        observations.append(dict(source_seconds=time, anchor_source_seconds=setup["source_pts_seconds"],
                                 current_id=current["id"], anchor_id=setup["id"], rep_id="S1",
                                 actor="Healthfx-demonstrator", view="near_side_image_left",
                                 image_size=current["image_size"], locked_side=locked.side,
                                 locked_indices=list(locked.indices), evidence_kind="real_cached_previously_admitted",
                                 first=first, second=second, adapter_kwargs=kwargs,
                                 result=result, expected=expected, old_geometry_agrees=geometry_matches_old,
                                 passed=result["relation"] == expected and result["affirmation"] == "Good, hips back."
                                 and geometry_matches_old))
    preserved = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest for p, digest in before.items())
    return dict(passed=all(r["passed"] for r in observations) and preserved,
                observations=observations, protected_sha256=before, protected_unchanged=preserved,
                source_id="t_QsjDtqHN4", source_name="Healthfx — Body Squat, a physiotherapy perspective",
                same_bout=True, distinct_current_frames=True, independent_samples=False,
                source_context="S1 side-view lowering; prior admitted operational window and fixed model-left leg",
                caveat="Two correlated prefix windows share the same setup; not new human labels, independent reps, correction examples or phase recognition.",
                new_pose_calls=0, training=0, reference_fits=0, new_labels=0, threshold_changes=0)


def main():
    first, second = run(), run()
    assert first == second, "Cached replay must reproduce exactly"
    first["reproducible"] = True
    (OUT / "DENSE_HEALTHFX_REPLAY.json").write_text(json.dumps(first, indent=2)+"\n")
    print(json.dumps(dict(passed=first["passed"], observations=[dict(time=r["source_seconds"],
                      hip_back=r["result"]["value"], knee_bend=r["result"]["evidence"]["knee_bend_change_degrees"],
                      relation=r["result"]["relation"], side=r["locked_side"])
                      for r in first["observations"]], reproducible=True)))
    if not first["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
