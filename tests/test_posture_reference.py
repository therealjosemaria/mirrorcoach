import copy

import pytest

from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import KEYS


def model():
    return {'feature_keys':list(KEYS),'banks':[{'phase':'bottom_hold','reference_seconds':1.2,
        'mean':[80,90,70,80],'precision':[[float(i==j) for j in range(4)] for i in range(4)]}]}


def row(values):
    return {**dict(zip(KEYS,values)),**{k.replace('_degrees','_visibility'):.9 for k in KEYS}}


def test_reference_distance_sensitive_to_geometry_with_lower_body_priority():
    runtime=PostureReference(model())
    assert runtime.score(row([80,90,70,80]),'bottom_hold')['distance']==0
    knee=runtime.score(row([70,90,70,80]),'bottom_hold')['distance']
    hip=runtime.score(row([80,90,60,80]),'bottom_hold')['distance']
    assert knee>hip>0


def test_left_right_swap_is_feature_invariant_not_a_side_specific_fault():
    runtime=PostureReference(model())
    direct=runtime.score(row([80,90,70,80]),'bottom_hold')
    swapped=runtime.score(row([90,80,80,70]),'bottom_hold')
    assert direct['distance']==swapped['distance']==0
    assert swapped['comparison_orientation']=='left_right_swapped'


def test_unknown_visibility_phase_and_nonfinite_features_abstain():
    runtime=PostureReference(model());query=row([80,90,70,80]);query['left_knee_visibility']=.1
    assert runtime.score(query,'bottom_hold')['distance'] is None
    assert runtime.score(row([80,90,70,80]),'unknown')['distance'] is None
    assert runtime.score(row([float('nan'),90,70,80]),'bottom_hold')['distance'] is None


def test_non_positive_or_asymmetric_precision_rejected():
    bad=copy.deepcopy(model());bad['banks'][0]['precision'][0][0]=-1
    with pytest.raises(ValueError):PostureReference(bad)
    bad=copy.deepcopy(model());bad['banks'][0]['precision'][0][1]=2
    with pytest.raises(ValueError):PostureReference(bad)


def test_posture_score_does_not_silently_change_with_query_clock():
    runtime=PostureReference(model());query=row([75,85,70,80])
    assert runtime.score({**query,'seconds':1},'bottom_hold')==runtime.score({**query,'seconds':10},'bottom_hold')
