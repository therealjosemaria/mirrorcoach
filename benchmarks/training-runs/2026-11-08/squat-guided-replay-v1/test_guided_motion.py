import math
import pytest
from motion import Movement,knee_angle


def test_single_causal_squat_sequence():
    m=Movement();out=[]
    for i,a in enumerate([175,172,164,163,150,140,139,142,151,169,175]):
        e=m.observe(i*.2,a)
        if e:out.append(e)
    assert out==['lowering','rising','standing']
    assert m.observe(2.2,175) is None


def test_single_downward_jitter_does_not_emit_or_look_ahead():
    m=Movement()
    assert [m.observe(i*.2,a) for i,a in enumerate([175,160,175,160,175])]==[None]*5
    with pytest.raises(ValueError):m.observe(1.5,170)


def test_knee_angle_uses_current_visible_points():
    points=[[0,0,0,1] for _ in range(33)]
    points[23][:2]=[.5,.2];points[25][:2]=[.5,.5];points[27][:2]=[.8,.5]
    assert knee_angle(points,[400,400],(23,25,27))==pytest.approx(90)
    points[27][3]=.1
    with pytest.raises(ValueError):knee_angle(points,[400,400],(23,25,27))
