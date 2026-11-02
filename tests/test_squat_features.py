import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('squat_training', Path(__file__).parents[1] / 'scripts/train_squat_form.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_features_ignore_translation_and_uniform_scale():
    points = [[.1 + i * .01, .2 + i * .01, .8] for i in range(33)]
    expected = module.geometry_features(points, 640, 480)
    transformed = [[x * 2 + .1, y * 2 + .2, v] for x, y, v in points]
    assert module.geometry_features(transformed, 640, 480) == pytest.approx(expected)
    assert module.geometry_features(points, 320, 240) == pytest.approx(expected)
    assert len(expected) == 99


def test_features_reject_degenerate_and_nonfinite_poses():
    with pytest.raises(ValueError, match='Degenerate'):
        module.geometry_features([[.5, .5, 1]] * 33, 640, 480)
    with pytest.raises(ValueError, match='Non-finite'):
        module.geometry_features([[float('nan'), .5, 1]] * 33, 640, 480)
    with pytest.raises(ValueError, match='33 joints'):
        module.geometry_features([], 640, 480)
