"""Reproduce exposed cached hip checks, without pose inference or model calls."""

import hashlib
import json
from pathlib import Path

from mirrorcoach.hip_response import assess


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
CONTRACT = ROOT / "benchmarks/training-runs/2026-11-04/hip-practice-baseline-v1/CONTRACT.json"
LOCKED = ROOT / "benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json"


def main():
    contract = json.loads(CONTRACT.read_text())
    protected = [CONTRACT, LOCKED, ROOT / "mirrorcoach/hip_practice.py",
                 ROOT / "mirrorcoach/locked_hip_leg.py"]
    for case in contract["cases"]:
        protected.extend(ROOT / path for path in case["paths"])
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in protected}
    real = []
    for case in contract["cases"]:
        first, second = [json.loads((ROOT / path).read_text())["measurement"]
                         for path in case["paths"]]
        result = assess(first, second, facing=contract["facing"], phase="lowering",
                        reference_id="hip-practice-direction-v1", evidence_id=case["id"],
                        context_compatible=True)
        real.append(dict(case_id=case["id"], name=case["name"],
                         source_seconds=case["source_seconds"], evidence_kind="real_cached_exposed_positive",
                         expected="inside", passed=result["relation"] == "inside", result=result))
    locked = json.loads(LOCKED.read_text())
    measurements = {row["source_seconds"]: row["measurement"] for row in locked["sequence"]}
    for time in (4.0, 4.2, 4.4, 4.6):
        result = assess(measurements[3.6], measurements[time], facing="image_right",
                        phase="lowering", reference_id="PureGym-locked-direction-v1",
                        evidence_id=f"PureGym-{time}", context_compatible=True)
        real.append(dict(case_id=f"PureGym-{time}", name="PureGym — How to bodyweight squat",
                         source_seconds=[3.6, time], evidence_kind="real_cached_exposed_positive",
                         expected="inside", passed=result["relation"] == "inside", result=result))
    # Hand-authored controls exercise response states; they are not video-derived
    # correction, response-to-instruction or overcorrection observations.
    synthetic = []
    first = dict(observable=True, hip_relative_ankle_x_pixels=0, knee_internal_degrees=170)
    scenarios = [("initial_no_back", -12, "lowering", True, "below"),
                 ("toward_back_but_still_forward", -6, "lowering", True, "below"),
                 ("stagnation", -6, "lowering", True, "below"),
                 ("following", 8, "lowering", True, "inside"),
                 ("recurrence", -4, "lowering", True, "below"),
                 ("ascent_is_not_lowering", 8, "ascent", True, "unavailable"),
                 ("explicit_floor_context", 8, "floor", False, "unavailable")]
    for label, hip, phase, compatible, expected in scenarios:
        second = dict(observable=True, hip_relative_ankle_x_pixels=hip, knee_internal_degrees=120)
        result = assess(first, second, facing="image_left", phase=phase,
                        reference_id="synthetic-fixed-window", evidence_id=label,
                        context_compatible=compatible)
        synthetic.append(dict(case_id=label, evidence_kind="synthetic", expected=expected,
                              passed=result["relation"] == expected, result=result))
    result = assess(first, dict(observable=True, hip_relative_ankle_x_pixels=15, knee_internal_degrees=120),
                    facing="image_left", phase="lowering", reference_id="synthetic-upper-only",
                    evidence_id="unsupported_upper_direction", context_compatible=True,
                    upper=10, reference_phase="lowering")
    synthetic.append(dict(case_id="unsupported_upper_direction", evidence_kind="synthetic",
                          expected="above with no spoken cue", passed=result["relation"] == "above"
                          and result["correction"] is None and result["affirmation"] is None, result=result))
    unchanged = all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == value
                    for path, value in before.items())
    report = dict(passed=all(row["passed"] for row in real + synthetic) and unchanged,
                  real_cases=real, synthetic_cases=synthetic, protected_sha256=before,
                  protected_unchanged=unchanged,
                  new_pose_calls=0, training_updates=0, reference_fits=0,
                  source_downloads=0, review_model_calls=0,
                  scope="Exposed cached following regressions and labelled synthetic controls; not real corrective accuracy.")
    (OUT / "REPLAY.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(dict(passed=report["passed"], real_passes=sum(row["passed"] for row in real),
                          real_total=len(real), synthetic_passes=sum(row["passed"] for row in synthetic),
                          synthetic_total=len(synthetic), protected_unchanged=unchanged)))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
