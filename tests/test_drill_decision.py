"""Synthetic decision mechanics, NOT training examples or coaching accuracy."""
import copy
import pytest
from mirrorcoach.drill_decision import CONTEXT,DrillDecisionSession
from scripts.evaluate_coaching_batch import evaluate_decision_events


def drill(phase='descent',band=None):
    return {'id':'synthetic-selected-drill','explicitly_selected':True,'selection_provenance':'synthetic unit fixture, not user prescription',
            'context':dict(CONTEXT),'phase_bands_seconds':{phase:band or [1.75,2.25]},'benchmark_scenario':True}


def event(t=2):
    return {'source_video_sha256':'synthetic-source','last_input_seconds':t,'cycle_id':f'cycle-{t}',
            'context':dict(CONTEXT),'activity_support':'synthetic_fixture','fully_bounded_cycle':True,
            'generated_at':t,'evidence_end_seconds':t,'source_fps':16,'minimum_anchor_visibility':.9,
            'feature_cycle_status':'valid_complete_fresh_gap_checked',
            'causal_durations_seconds':{'descent':.5,'bottom_hold':.1,'ascent':.5,'total':1.1},
            'refined_durations_seconds':{'descent':.6,'bottom_hold':.1,'ascent':.6,'total':1.3}}


def test_no_selected_intent_never_turns_novelty_or_anatomical_proposals_into_cue():
    session=DrillDecisionSession()
    for t in [2,4,6,12]:
        e=event(t);e.update(normality_distance=99999,proposed_fault='foot_pressure_or_joint_load')
        r=session.update(e)
        assert not r['session']['pt_cues'] and r['decision_reason']=='no_selected_drill'


def test_two_distinct_cycles_cooldown_and_prefix_stability():
    inputs=[event(t) for t in (2,4,6,12)];s=DrillDecisionSession(drill());full=[s.update(e) for e in inputs]
    assert [bool(r['session']['pt_cues']) for r in full]==[False,True,False,True]
    assert full[1]['session']['narration']=='For this drill, lower more slowly.'
    for n in (1,2,3):
        s=DrillDecisionSession(drill());assert [s.update(e) for e in inputs[:n]]==full[:n]


@pytest.mark.parametrize('change,reason',[({'fully_bounded_cycle':False},'incomplete_cycle'),
 ({'minimum_anchor_visibility':.2},'unsupported_feature_confidence'),
 ({'feature_cycle_status':'gap'},'unsupported_feature_cycle'),
 ({'activity_support':'unknown'},'unsupported_activity_evidence'),
 ({'evidence_end_seconds':5},'stale_or_future_evidence')])
def test_uncertain_observation_breaks_persistence(change,reason):
    s=DrillDecisionSession(drill());s.update(event(2));bad=event(4);bad.update(change)
    assert s.update(bad)['decision_reason']==reason
    assert not s.update(event(6))['session']['pt_cues']


def test_uncertainty_overlapping_target_abstains_instead_of_picking_one_estimator():
    s=DrillDecisionSession(drill())
    for t in (2,4):
        e=event(t);e['refined_durations_seconds']={'descent':2.,'bottom_hold':.1,'ascent':.6,'total':2.7}
        r=s.update(e);assert not r['action_candidates'] and not r['session']['pt_cues']
        assert r['decision_reason']=='no_unambiguous_target_departure'


def test_pulse_half_and_weighted_contexts_do_not_trigger_full_standing_or_temporal_correction():
    for field,value in [('range_mode','pulses'),('range_mode','half_squat'),('loading','dumbbell'),('exercise','rest')]:
        s=DrillDecisionSession(drill())
        for t in (2,4):
            e=event(t);e['context'][field]=value;r=s.update(e)
            assert not r['session']['pt_cues'] and r['decision_reason']=='unsupported_or_mismatched_context'


def test_pause_action_requires_explicit_pause_target_and_preserves_measurement_evidence():
    s=DrillDecisionSession(drill('bottom_hold',[.75,1.25]));s.update(event(2));r=s.update(event(4))
    assert r['session']['narration']=='For this drill, pause longer at the bottom.'
    assert r['phase_evidence']['bottom_hold']['selected_target_seconds']==[.75,1.25]
    assert not r['anatomical_correctness_claim']


def test_duplicate_cycle_does_not_confirm_and_configuration_is_immutable():
    d=drill();s=DrillDecisionSession(d);d['phase_bands_seconds']['descent']=[0,1]
    e=event(2);s.update(e);duplicate=event(4);duplicate['cycle_id']=e['cycle_id']
    assert s.update(duplicate)['decision_reason']=='duplicate_cycle'
    assert not s.update(event(6))['session']['pt_cues']
    assert s.update(event(8))['session']['pt_cues']


def test_same_runner_separates_recording_state_and_is_deterministic():
    events=[event(t) for t in (2,4)];other=copy.deepcopy(event(6));other['source_video_sha256']='other';events.append(other)
    a=evaluate_decision_events({'events':events},drill());b=evaluate_decision_events({'events':events},drill())
    assert a==b and a['summary']['spoken_action_events']==1 and a['summary']['recordings']==2
    assert evaluate_decision_events({'events':events})['summary']['spoken_action_events']==0


def test_unselected_or_unsupported_drill_configuration_rejected():
    d=drill();d['explicitly_selected']=False
    with pytest.raises(ValueError):DrillDecisionSession(d)
    d=drill();d['context']['range_mode']='pulses'
    with pytest.raises(ValueError):DrillDecisionSession(d)
