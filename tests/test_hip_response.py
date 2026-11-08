import copy
import json
from pathlib import Path

import pytest

from mirrorcoach.hip_response import assess


ROOT = Path(__file__).resolve().parents[1]


def observation(hip, knee):
    return dict(observable=True, hip_relative_ankle_x_pixels=hip,
                knee_internal_degrees=knee)


def call(first=None, second=None, **kwargs):
    args = dict(facing="image_left", phase="lowering", reference_id="sign-only-v1",
                evidence_id="synthetic-window", context_compatible=True)
    args.update(kwargs)
    return assess(observation(0, 170) if first is None else first,
                  observation(10, 120) if second is None else second, **args)


def test_supported_direction_and_match():
    matched = call()
    assert matched["relation"] == "inside"
    assert matched["affirmation"] == "Good, hips back."
    assert matched["correction"] is None
    for value in (0, -8):
        result = call(second=observation(value, 120))
        assert result["relation"] == "below"
        assert result["distance"] == -value
        assert result["correction"] == "As you lower, move your hips back."
        assert result["affirmation"] is None


def test_facing_flip_and_knee_bending_boundary():
    assert call(second=observation(-10, 160), facing="image_right")["relation"] == "inside"
    assert call(second=observation(10, 160.01))["relation"] == "unavailable"


def test_no_invented_upper_or_reverse_instruction():
    assert call(second=observation(1000, 120))["relation"] == "inside"
    above = call(upper=8, reference_phase="lowering")
    assert above["relation"] == "above"
    assert above["distance"] == 2
    assert above["correction"] is None and above["affirmation"] is None
    assert "unsupported" in above["reason"]
    assert call(upper=8)["relation"] == "unavailable"
    assert call(upper=8, reference_phase="initiation")["relation"] == "unavailable"


@pytest.mark.parametrize("phase", [None, "standing", "ascent", "hold", "walking", "floor"])
def test_no_lowering_claim_from_other_or_missing_phase(phase):
    result = call(phase=phase)
    assert result["relation"] == "unavailable"
    assert result["affirmation"] is None and result["correction"] is None


@pytest.mark.parametrize("kwargs", [
    {"context_compatible": False}, {"context_compatible": 1},
    {"reference_id": ""}, {"evidence_id": ""}, {"facing": "unknown"},
    {"minimum_bend": 0}, {"minimum_bend": float("nan")},
    {"upper": float("inf")}, {"upper": True}, {"upper": -1},
    {"reference_phase": "initiation"},
])
def test_unadmitted_parameters_never_become_feedback(kwargs):
    result = call(**kwargs)
    assert result["relation"] == "unavailable"
    assert result["affirmation"] is None and result["correction"] is None


@pytest.mark.parametrize("bad", [None, True, float("nan"), float("inf"), "10"])
def test_invalid_measurements(bad):
    assert call(second=observation(bad, 120))["relation"] == "unavailable"


def test_unobservable_and_arithmetic_overflow():
    missing = observation(0, 120)
    missing["observable"] = False
    assert call(second=missing)["relation"] == "unavailable"
    assert call(first=observation(-1e308, 170), second=observation(1e308, 120))["relation"] == "unavailable"
    assert call(first=observation(0, 1e308), second=observation(10, -1e308))["relation"] == "unavailable"


def test_real_cached_two_positive_windows():
    fixture = json.loads((ROOT / "benchmarks/training-runs/2026-11-09/technique-response-v1/hips/BASELINE_MEASUREMENTS.json").read_text())
    for case in fixture["cases"]:
        records = case["measurements"]
        before = copy.deepcopy(records)
        result = call(first=records[0], second=records[1], evidence_id=case["case_id"])
        assert result["relation"] == "inside"
        assert records == before
        # Verify provenance locally where the intentionally excluded inputs exist;
        # a clean clone tests exactly the same numeric pairs without those files.
        for path, expected in zip(case["source_paths"], records):
            if (ROOT / path).exists():
                assert json.loads((ROOT / path).read_text())["measurement"] == expected


def test_real_cached_locked_leg_four_positive_windows():
    replay = json.loads((ROOT / "benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json").read_text())
    rows = {row["source_seconds"]: row["measurement"] for row in replay["sequence"]}
    for time in (4.0, 4.2, 4.4, 4.6):
        result = call(first=rows[3.6], second=rows[time], facing="image_right",
                      evidence_id=f"PureGym-{time}")
        assert result["relation"] == "inside"
        assert result["affirmation"] == "Good, hips back."
