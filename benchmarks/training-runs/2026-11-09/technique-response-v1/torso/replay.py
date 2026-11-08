"""Replay existing measurements only; run from the repository with PYTHONPATH=."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

from mirrorcoach.torso_response import assess


def main():
    here = Path(__file__).resolve().parent
    repo = here.parents[4]
    contract = json.loads((here / "CONTRACT.json").read_text())
    reference = contract["reference"]
    old = repo / "benchmarks/training-runs/2026-11-04"
    old_contract_path = old / "torso-inclination-feedback-v1/CONTRACT.json"
    old_contract = json.loads(old_contract_path.read_text())
    current = old_contract["current"]
    raw_path = repo / current["raw_path"]
    assert hashlib.sha256(raw_path.read_bytes()).hexdigest() == current["raw_sha256"]
    helper_path = old / "torso-inclination-v1/measurement/measure_cached.py"
    spec = importlib.util.spec_from_file_location("cached_torso_geometry", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    raw = json.loads(raw_path.read_text())
    geometry = helper.inspect_angle(raw["points"], current["image_size"],
                                    current["transform"], current["facing"],
                                    current["coordinate_space"])
    angle = geometry["native_forward_positive_degrees"]
    assert math.isclose(angle, current["native_forward_positive_degrees"], abs_tol=1e-10)
    context = {k: reference[k] for k in ("exercise", "view_context", "position_context")}
    positive = assess(angle, reference, evidence_id="Hfull2_67.3", **context)
    assert positive["relation"] == "inside"
    measurements = old / "four-component-measurement-v2/MEASUREMENTS.json"
    trace = []
    for row in json.loads(measurements.read_text())["samples"]:
        torso = row.get("torso", {})
        if torso.get("eligible"):
            assert row["view"] == "side" and torso["view_phase_expected"]
            assert not torso["precondition_excluded"]
            result = assess(torso["angle_degrees"], reference,
                            evidence_id=row["id"], **context)
            assert (result["relation"] == "inside") == torso["match"]
            trace.append(dict(source_pts_seconds=row["source_pts_seconds"],
                              rep_id=row["rep_id"], original_match=torso["match"],
                              response=result))
    assert len(trace) == 7
    assert [x["response"]["relation"] for x in trace] == [
        "inside", "above", "above", "above", "inside", "inside", "inside"]
    protected = [old_contract_path, raw_path, helper_path, measurements,
                 repo / "mirrorcoach/torso_inclination.py",
                 repo / "mirrorcoach/coaching_dictionary.py"]
    output = dict(status="numeric_and_supported_direction_adapter_pass",
                  new_pose_calls=0, refits=0, training=0,
                  known_exposed_positive=positive, cached_trace=trace,
                  trace_scope="Two selected low-squat windows, not continuous full descent/ascent; context supplied from prior eligibility",
                  corrective_accuracy="UNMEASURED: first low window numeric departures remain, not independent fault labels",
                  input_sha256={str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in protected})
    (here / "REPLAY.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    print(json.dumps(dict(positive=positive["relation"], trace_rows=len(trace),
                         matches=sum(x["original_match"] for x in trace),
                         numeric_departures=3, new_pose_calls=0)))


if __name__ == "__main__":
    main()
