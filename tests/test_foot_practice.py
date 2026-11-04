import math
import pytest
from mirrorcoach.foot_practice import assess


def pose(outward=.1):
    p=[[0.,0.,0.,1.] for _ in range(33)]
    for i,xyz in {11:(.3,1.5,0),12:(-.3,1.5,0),23:(.2,1,0),24:(-.2,1,0),
                  27:(.2,0,0),28:(-.2,0,0),29:(.2,0,0),30:(-.2,0,0),
                  31:(.2+outward,0,.3),32:(-.2-outward,0,.3)}.items():p[i]=[*xyz,1.]
    return p


@pytest.mark.parametrize('outward,expected',[(.1,'affirmation'),(0,'adjustment'),(-.1,'adjustment')])
def test_source_practice_direction(outward,expected):
    assert assess(pose(outward),exercise='bodyweight_squat')['outcome']==expected


def test_body_relative_features_rotate_with_coordinate_frame():
    p=pose();c=math.cos(.7);s=math.sin(.7)
    q=[[c*x+s*z,y,-s*x+c*z,v] for x,y,z,v in p]
    first=assess(p,exercise='bodyweight_squat');second=assess(q,exercise='bodyweight_squat')
    assert first['outcome']==second['outcome']=='affirmation'
    for name in ['model_left_outward_component','model_right_outward_component']:
        assert first['evidence'][name]==pytest.approx(second['evidence'][name])


def test_translation_and_uniform_scale_preserve_direction():
    p=pose();q=[[x*3+10,y*3-4,z*3+2,v] for x,y,z,v in p]
    a=assess(p,exercise='bodyweight_squat');b=assess(q,exercise='bodyweight_squat')
    assert a['outcome']==b['outcome']
    assert a['evidence']['model_left_outward_component']==pytest.approx(b['evidence']['model_left_outward_component'])


def test_one_nonfollowing_foot_selects_adjustment():
    p=pose();p[31]=[.1,0,.3,1.]
    assert assess(p,exercise='bodyweight_squat')['outcome']=='adjustment'


@pytest.mark.parametrize('kind',['collapsed','nonfinite','low_visibility'])
def test_unreliable_geometry_not_praised(kind):
    p=pose()
    if kind=='collapsed':p[31]=p[29][:]
    elif kind=='nonfinite':p[31][0]=float('nan')
    else:p[31][3]=0
    with pytest.raises(ValueError):assess(p,exercise='bodyweight_squat')


def test_known_exercise_required():
    with pytest.raises(ValueError):assess(pose(),exercise='deadlift')
