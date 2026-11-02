import importlib.util
import math
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('motion_audit',Path(__file__).parents[1]/'scripts/audit_squat_motion.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_angle_is_translation_scale_and_rotation_invariant():
    assert module.angle((0,0),(0,1),(1,1))==pytest.approx(90)
    assert module.angle((2,2),(2,4),(4,4))==pytest.approx(90)
    assert module.angle((1,0),(0,0),(-1,0))==pytest.approx(180)
    with pytest.raises(ValueError):module.angle((0,0),(0,0),(1,1))


def test_features_mask_unreliable_or_out_of_frame_knee():
    points=[[.5,.5,0,0] for _ in range(33)]
    for i,p in zip((23,25,27),[(.5,.2,0,.9),(.5,.5,0,.8),(.8,.5,0,.7)]):points[i]=list(p)
    assert module.features(points,640,480)['left_knee_degrees']==pytest.approx(90)
    points[27][3]=.1
    assert module.features(points,640,480)['left_knee_degrees'] is None
    points[27][3]=.9;points[27][0]=1.2
    assert module.features(points,640,480)['left_knee_degrees'] is None


def rows_for_angles(values):
    return [{'seconds':i*.1,'left_knee_degrees':v,'left_visibility':.9,
             'right_knee_degrees':None,'right_visibility':0} for i,v in enumerate(values)]


def test_counter_reuses_existing_counter_and_rejects_jitter():
    cycle=[175]*12+[150,130,110]+[95]*12+[110,130,150]+[175]*12
    assert module.count_diagnostic(rows_for_angles(cycle+cycle))['complete_count']==2
    assert module.count_diagnostic(rows_for_angles([175,174,173,175]*20))['complete_count']==0


def test_tracking_gap_cannot_complete_a_rep():
    rows=rows_for_angles([175]*12+[95]*15+[None]+[175]*15)
    assert module.count_diagnostic(rows)['complete_count']==0
    rows=rows_for_angles([175]*12+[95]*15+[175]*15)
    for row in rows[27:]:row['seconds']+=1
    assert module.count_diagnostic(rows)['complete_count']==0


def test_duplicate_or_nonfinite_time_rejected():
    rows=rows_for_angles([175]*5);rows[-1]['seconds']=rows[-2]['seconds']
    with pytest.raises(ValueError):module.count_diagnostic(rows)
    rows[-1]['seconds']=float('nan')
    with pytest.raises(ValueError):module.count_diagnostic(rows)
    with pytest.raises(ValueError):module.propose_phases(rows,'left')


def test_phase_proposals_use_time_and_preserve_long_hold():
    values=[175]*5+[165,155,145,135,125,115]+[115]*12+[125,135,145,155,165,175]+[175]*5
    rows=rows_for_angles(values)
    result=module.propose_phases(rows,'left',alpha=1,confirm_frames=1)
    phases=[s['phase'] for s in result['segments']]
    assert phases==['standing','descent','bottom_hold','ascent','standing']
    hold=result['segments'][2]
    assert hold['end']-hold['start']==pytest.approx(1.2)
    assert all(s['confirmed_at']>=s['start'] for s in result['segments'])
    slower=[{**r,'seconds':r['seconds']*2} for r in rows]
    doubled=module.propose_phases(slower,'left',alpha=1,confirm_frames=1)
    assert doubled['segments'][2]['end']-doubled['segments'][2]['start']==pytest.approx(2.4)


def test_phase_proposal_does_not_span_missing_pose():
    rows=rows_for_angles([175]*6+[None]*3+[115]*6)
    segments=module.propose_phases(rows,'left',alpha=1,confirm_frames=1)['segments']
    assert segments[0]['end'] < segments[1]['start']
    assert segments[1]['phase']=='bottom_hold'
