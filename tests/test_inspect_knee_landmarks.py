import pytest
from scripts.inspect_knee_landmarks import CHAINS,projected_angle


def points(triple):
    p=[[0.,0.,0.,1.] for _ in range(33)]
    for index,xy in zip(CHAINS['left'],triple):p[index]=[*xy,0.,1.]
    return p


def test_projected_angle_and_fixed_side():
    p=points([(0.,0.),(.5,.5),(1.,0.)])
    assert projected_angle(p,200,100,'left')==pytest.approx(126.86989765)
    assert CHAINS['left']==(23,25,27) and CHAINS['right']==(24,26,28)
    with pytest.raises(ValueError):projected_angle(p,200,100,'auto')


def test_low_visibility_and_out_of_frame_do_not_return_angle():
    p=points([(0.,0.),(.5,.5),(1.,0.)]);p[25][3]=.59
    assert projected_angle(p,200,100,'left') is None
    p[25]=[2.,.5,0.,1.]
    assert projected_angle(p,200,100,'left') is None


def test_straighter_and_bent_geometry_are_distinct():
    assert projected_angle(points([(.5,0),(.5,.5),(.5,1)]),100,100,'left')==pytest.approx(180)
    assert projected_angle(points([(.5,0),(.5,.5),(1,.5)]),100,100,'left')==pytest.approx(90)
