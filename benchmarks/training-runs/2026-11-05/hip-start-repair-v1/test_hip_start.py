import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("hip_start", Path(__file__).with_name("hip_start.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def point(x, knee=100, observable=True):
    return dict(observable=observable, hip_relative_ankle_x_pixels=x,
                knee_internal_degrees=knee)


def test_start_claim_does_not_turn_into_more_back_demand_at_depth():
    policy = mod.HipStartGuidance(point(20, 170), facing="image_left")
    first = policy.update(point(33))
    assert first["message"] == mod.AFFIRMATION
    assert policy.update(point(13, 80)) is None
    assert policy.observation["message"] == mod.AFFIRMATION
    first["message"] = "mutated"
    assert policy.observation["message"] == mod.AFFIRMATION


@pytest.mark.parametrize("x", [20, 10])
def test_absent_start_still_instructs_and_cannot_look_ahead(x):
    policy = mod.HipStartGuidance(point(20, 170), facing="image_left")
    assert policy.update(point(x))["message"] == "As you lower, move your hips back."
    assert policy.update(point(40)) is None
    assert policy.observation["outcome"] == "adjustment"


def test_mirror_and_new_bout_do_not_inherit_positive_observation():
    policy = mod.HipStartGuidance(point(-20, 170), facing="image_right")
    assert policy.update(point(-33))["message"] == mod.AFFIRMATION
    next_bout = mod.HipStartGuidance(point(-20, 170), facing="image_right")
    assert next_bout.update(point(-10))["outcome"] == "adjustment"


def test_bad_or_not_yet_bending_measurement_cannot_be_affirmed():
    policy = mod.HipStartGuidance(point(20, 170), facing="image_left")
    for p in (point(33, observable=False), point(float("nan")), point(33, 170)):
        with pytest.raises(ValueError):
            policy.update(p)
        assert policy.observation is None
