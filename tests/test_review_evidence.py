import copy
import hashlib
import json

import pytest

from mirrorcoach.review_evidence import load_verified_pair,plan_evidence,select_numeric_measurement,foot_source_coverage
from mirrorcoach.multicomponent_coach import compile_review
from test_multicomponent_coach import inputs


def pair():
    numeric,_=inputs();c=numeric['cycles'][0];c['generated_at']=5.0625;c['measurement']['generated_at']=5.0625
    trace={'video_sha256':'a','records':[{'fully_bounded_cycle':True,'generated_at':5.0625,
           'refined_boundaries':{'descent_start':3.,'bottom_reached':4.,'ascent_start':4.,'standing_reached':5.}}]}
    return numeric,trace


def test_result_frame_uses_emission_while_preserving_actual_standing():
    n,t=pair();result=plan_evidence(n,t,[i/16 for i in range(100)])
    assert result['rejected']==[]
    p=result['plans'][0];assert p['times']==[3.,4.,5.0625]
    assert p['actual_standing_reached_seconds']==5. and p['numeric_emitted_at_seconds']==5.0625
    assert select_numeric_measurement(n['cycles'],5.)==(None,'awaiting_measurement')
    assert select_numeric_measurement(n['cycles'],p['available_at_seconds'])[1]=='ready'


def test_prefix_consistency_future_measurements_do_not_change_waiting_reason():
    n,t=pair()
    for clock in (0.,4.,5.,5.0625,5.75,6.):
        prefix=[c for c in n['cycles'] if c['generated_at']<=clock]
        assert select_numeric_measurement(n['cycles'],clock)==select_numeric_measurement(prefix,clock)


def test_trace_hash_and_schema_must_match_before_planning(tmp_path):
    n,t=pair();trace=tmp_path/'trace.json';trace.write_text(json.dumps(t));n['component_report_sha256']=hashlib.sha256(trace.read_bytes()).hexdigest()
    numeric=tmp_path/'numeric.json';numeric.write_text(json.dumps(n));assert load_verified_pair(numeric,trace)==(n,t)
    trace.write_text(json.dumps(dict(t,extra='different run')))
    with pytest.raises(ValueError,match='exact component trace'):load_verified_pair(numeric,trace)


def test_missing_frames_and_stale_evidence_are_rejected_without_inventing_endpoints():
    n,t=pair();assert plan_evidence(n,t,[3.,4.,5.])['rejected'][0]['reason']=='emission_beyond_available_frames'
    assert plan_evidence(n,t,[3.,4.,6.])['rejected'][0]['reason']=='stale_at_first_available_frame'
    t['records'][0]['refined_boundaries']['standing_reached']=4.9
    with pytest.raises(ValueError,match='endpoint mismatch'):plan_evidence(n,t,[3.,4.,5.0625])


def test_waiting_stale_invalid_and_missing_are_not_visibility_instructions():
    n,v=inputs();n['cycles'][0]['generated_at']=5.0625
    r=compile_review(n,v);assert r['knee_range']['measurement_status']=='awaiting_measurement'
    assert 'whole squat in view' not in r['narration'] and 'movement smooth' in r['narration']
    for change,wanted in [('stale','stale_measurement'),('invalid','invalid_measurement'),('missing','unmeasured_cycle')]:
        n,_=inputs()
        if change=='stale':n['cycles'][0]['measurement']['standing_reached']=3.
        elif change=='invalid':n['cycles'][0]['measurement']['standing_reached']=float('nan')
        else:n['cycles'][0]['measurement']=None
        assert select_numeric_measurement(n['cycles'],5.)==(None,wanted)


def test_malformed_clocks_and_cross_source_plans_are_rejected():
    n,t=pair()
    for clocks in ([0.,0.],[0.,float('nan')],[-1.,0.]):
        with pytest.raises(ValueError):plan_evidence(n,t,clocks)
    t['video_sha256']='other'
    with pytest.raises(ValueError):plan_evidence(n,t,[3.,4.,5.0625])
    for clock in (True,-1.,float('inf')):
        with pytest.raises(ValueError):select_numeric_measurement(n['cycles'],clock)


def test_high_confidence_cannot_restore_foot_anchor_beyond_source_boundary():
    points=[[.5,.5,0.,.99] for _ in range(33)]
    assert foot_source_coverage([points])['foot_anchors_supported']
    points[31][1]=1.04
    coverage=foot_source_coverage([points]);assert not coverage['foot_anchors_supported']
    assert coverage['unsupported'][0]['reason']=='outside_source_frame'
    points[31][1]=.95;points[31][3]=.1
    assert not foot_source_coverage([points])['foot_anchors_supported']


def test_boundary_failure_overrides_planted_proposal_without_discarding_knee_feedback():
    n,v=inputs();v['sheet_sha256']='sheet'
    v['source_foot_coverage']={'source_video_sha256':'a','sheet_sha256':'sheet','foot_anchors_supported':False}
    r=compile_review(n,v)
    assert r['knee_range']['measurement_status']=='ready'
    assert set(r['foot_contact'].values())=={'unclear'} and 'look planted' not in r['narration']
    assert r['foot_position']['state']==r['foot_position']['toe_direction']=='unclear'
    assert 'both shoes and the floor' in r['narration'] and r['source_boundary_status']=='unsupported'
    v['source_foot_coverage']['sheet_sha256']='different'
    with pytest.raises(ValueError,match='coverage/source'):compile_review(n,v)
