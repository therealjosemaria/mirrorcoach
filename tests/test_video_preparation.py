import pytest

from scripts.prepare_offline_video import padded_roi


def test_body_roi_keeps_extremities_and_context_inside_image():
    points = [(20, 10), (80, 90), (10, 50), (90, 50)]
    x, y, w, h = padded_roi(points, 100, 100)
    assert 0 <= x < 10 and 0 <= y < 10
    assert 90 < x + w <= 100 and 90 < y + h <= 100
    assert all(x <= px <= x + w and y <= py <= y + h for px, py in points)
    assert all(v % 2 == 0 for v in (x, y, w, h))


@pytest.mark.parametrize("points", [[], [(1, 1)], [(float("nan"), 2)], [(200, 200), (300, 300)]])
def test_invalid_body_roi_is_rejected(points):
    with pytest.raises(ValueError):
        padded_roi(points, 100, 100)
