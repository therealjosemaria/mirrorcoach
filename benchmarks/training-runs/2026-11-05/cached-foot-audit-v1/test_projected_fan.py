import importlib.util
import math
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("projected_fan", Path(__file__).with_name("projected_fan.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def pose(toes=((20, 60), (80, 60))):
    points = [[.5, .5, 0., 1.] for _ in range(33)]
    for index, (x, y) in zip(module.INDICES, [(30, 30), (70, 30), *toes]):
        points[index] = [x / 100, y / 100, 0., 1.]
    return points


@pytest.mark.parametrize("toes,relation", [
    (((20, 60), (80, 60)), "corner_stable_projected_fan"),
    (((30, 60), (70, 60)), "corner_sensitive"),
    (((40, 60), (60, 60)), "corner_stable_projected_convergence"),
])
def test_projected_spread_and_corner_sensitivity_are_distinct(toes, relation):
    result = module.measure(pose(toes), [100, 100])
    assert result["relation"] == relation and result["corners"] == 256
    assert "Not outward yaw" in result["meaning"]


def test_nominal_descriptor_is_invariant_to_scale_translation_and_camera_roll():
    points = pose()
    first = module.measure(points, [100, 100])
    angle = .3
    rotated = [[.5 + (x-.5)*math.cos(angle)-(y-.5)*math.sin(angle),
                .5 + (x-.5)*math.sin(angle)+(y-.5)*math.cos(angle), z, v]
               for x, y, z, v in points]
    assert module.measure(rotated, [100, 100])["normalized_gap"] == pytest.approx(first["normalized_gap"])
    assert module.measure(points, [200, 200])["normalized_gap"] == first["normalized_gap"]
    moved = [[x+.01, y+.01, z, v] for x, y, z, v in points]
    assert module.measure(moved, [100, 100])["normalized_gap"] == pytest.approx(first["normalized_gap"])


def test_width_and_height_restore_pixels_before_distance_measurement():
    points = pose()
    resized = [[x, y/2, z, v] for x, y, z, v in points]
    assert module.measure(resized, [100, 200]) == module.measure(points, [100, 100])


@pytest.mark.parametrize("kind", ["missing", "visibility", "nonfinite", "frame", "heels", "axis"])
def test_invalid_measurement_is_not_promoted_to_a_pattern(kind):
    points = pose()
    if kind == "missing": points = None
    elif kind == "visibility": points[29][3] = .59
    elif kind == "nonfinite": points[29][0] = float("nan")
    elif kind == "frame": points[29][0] = -1
    elif kind == "heels": points[30] = points[29][:]
    else: points[31] = points[29][:]
    assert not module.measure(points, [100, 100])["observable"]
