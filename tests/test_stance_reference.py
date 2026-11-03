import pytest
from mirrorcoach.stance_reference import REQUIRED, CUE, measure, compare

RULES=dict(minimum_visibility=.6,minimum_shoulder_span_pixels=20,minimum_ankle_span_pixels=10)


def points(width):
    p=[[.5,.5,0,.99] for _ in range(33)]
    p[11][0]=.4; p[12][0]=.6
    p[27][0]=.5-width/2; p[28][0]=.5+width/2
    return p


def test_reference_relation_drives_cue_and_scale_is_normalized():
    reference=measure(points(.2),(640,360),RULES)
    small=measure(points(.1),(640,360),RULES)
    assert compare(reference,small,.1)['cue']==CUE
    assert compare(reference,reference,.1)['action']=='none'
    assert compare(reference,measure(points(.2),(320,180),RULES),.1)['action']=='none'


def test_missing_inferred_or_uncertain_feet_cannot_produce_instruction():
    reference=measure(points(.2),(640,360),RULES)
    for index in REQUIRED:
        p=points(.1);p[index][3]=.59
        assert compare(reference,measure(p,(640,360),RULES),.1)['action']=='cannot_assess'
    for y in (1.2,float('nan')):
        p=points(.1);p[27][1]=y
        assert not measure(p,(640,360),RULES)['observable']
    assert compare(reference,measure(None,(640,360),RULES),.1)['cue'] is None


def test_unusable_reference_wider_scope_and_small_spans_stop():
    with pytest.raises(ValueError):compare(dict(observable=False),dict(observable=False),.1)
    r=measure(points(.2),(640,360),RULES)
    with pytest.raises(ValueError,match='Wider'):compare(r,measure(points(.4),(640,360),RULES),.1)
    assert not measure(points(.2),(10,10),RULES)['observable']
