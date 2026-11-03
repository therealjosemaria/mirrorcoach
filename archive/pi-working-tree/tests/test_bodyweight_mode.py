"""Synthetic policy mechanics; no learned-coach accuracy labels."""
import copy
import pytest
from mirrorcoach.bodyweight_mode import MODE,OBSERVED_CONTEXT,BodyweightModeSession
from mirrorcoach.component_reference import COMPONENTS,ComponentReferenceMemory
from test_component_reference import sample


def setup():
    model=ComponentReferenceMemory([sample('ref','reference')])
    policy={'schema_version':1,'mode':MODE,'model_sha256':'fixture','observed_context':dict(OBSERVED_CONTEXT),'confirmations':2,'reminder_seconds':8.,
            'component_spans':{name:{'units':units,'observed_min':0.,'observed_max':1.} for name,(_,units,_) in COMPONENTS.items()}}
    return model,policy


def event(t=2,*,offset=0,clipped=False):
    q=sample('cycle-'+str(t),'query',offset);q['anchor_times_seconds']=[v+t-1 for v in q['anchor_times_seconds']]
    e={'cycle_id':q['id'],'source_video_sha256':q['video_sha256'],'last_input_seconds':t,'generated_at':t,'evidence_end_seconds':t,
       'fully_bounded_cycle':True,'observed_context':dict(OBSERVED_CONTEXT),'query':q}
    if clipped:e['framing_evidence']={'kind':'confirmed_source_clipping_with_current_boundary_points','source_video_sha256':q['video_sha256'],
       'source_visual_review_confirmed':True,'confirmation_provenance':'synthetic fixture, not a real source review',
       'frame_indices':[int((t-.125)*16),int((t-.0625)*16)],'times_seconds':[t-.125,t-.0625],'source_fps':16,'minimum_estimated_visibility':.9}
    return e


def test_resemblance_never_becomes_correct_or_safe_reassurance():
    m,p=setup();s=BodyweightModeSession(m,p)
    for t in (2,4,6):
        r=s.update(event(t));assert not r['session']['pt_cues'] and r['anatomical_action'] is None
        assert r['decision_reason']=='reference_resemblance_only_no_form_verdict'


def test_persistent_large_component_difference_is_recorded_but_not_a_correction():
    m,p=setup();s=BodyweightModeSession(m,p)
    assert not s.update(event(2,offset=20))['persistent_unmapped_differences']
    r=s.update(event(4,offset=20));assert r['persistent_unmapped_differences']
    assert r['decision_reason']=='persistent_reference_difference_without_justified_action'
    assert not r['session']['pt_cues'] and r['anatomical_action'] is None


def test_confirmed_current_framing_requires_two_cycles_and_cooldown():
    m,p=setup();s=BodyweightModeSession(m,p);events=[event(t,clipped=True) for t in (2,4,6,12)]
    full=[s.update(e) for e in events]
    assert [bool(r['session']['pt_cues']) for r in full]==[False,True,False,True]
    assert full[1]['session']['narration']=='Get both feet fully in view.'
    assert all(len(r['session']['pt_cues'])<=1 for r in full)
    for n in (1,2,3):
        other=BodyweightModeSession(m,p);assert [other.update(e) for e in events[:n]]==full[:n]


@pytest.mark.parametrize('field,value',[('loading','dumbbell'),('range_mode','pulses'),('intentional_drill','pause'),('intentional_drill','sumo'),('exercise','unknown')])
def test_other_drills_abstain_even_if_clipping_is_present(field,value):
    m,p=setup();s=BodyweightModeSession(m,p)
    for t in (2,4):
        e=event(t,clipped=True);e['observed_context'][field]=value;r=s.update(e)
        assert not r['session']['pt_cues'] and r['decision_reason']=='unsupported_or_mismatched_bodyweight_context'


@pytest.mark.parametrize('change',[{'source_visual_review_confirmed':False},{'minimum_estimated_visibility':.2},{'times_seconds':[10.,11.]},{'source_video_sha256':'other'},{'confirmation_provenance':''}])
def test_predicted_uncertain_stale_future_or_wrong_source_clipping_does_not_cue(change):
    m,p=setup();s=BodyweightModeSession(m,p)
    for t in (2,4):
        e=event(t,clipped=True);e['framing_evidence'].update(change);assert not s.update(e)['session']['pt_cues']


def test_unknown_body_pose_duplicate_and_intervening_invalid_evidence_break_confirmation():
    m,p=setup();s=BodyweightModeSession(m,p);first=event(2,clipped=True);s.update(first)
    duplicate=event(4,clipped=True);duplicate['cycle_id']=first['cycle_id'];duplicate['query']['id']=first['cycle_id']
    assert s.update(duplicate)['decision_reason']=='duplicate_cycle'
    assert not s.update(event(6,clipped=True))['session']['pt_cues']
    e=event(8,clipped=True);e['query']['anchor_visibility'][0]=.1
    assert not s.update(e)['session']['pt_cues']
    assert not s.update(event(10,clipped=True))['session']['pt_cues']


def test_query_identity_future_cycle_and_cross_recording_cannot_reuse_evidence():
    m,p=setup();s=BodyweightModeSession(m,p);bad=event(2);bad['source_video_sha256']='other'
    with pytest.raises(ValueError):s.update(bad)
    s.update(event(2));bad=event(4);bad['evidence_end_seconds']=5
    assert s.update(bad)['decision_reason']=='stale_future_or_unaligned_cycle'
    bad=event(6);bad['source_video_sha256']='new';bad['query']['video_sha256']='new'
    with pytest.raises(ValueError):s.update(bad)
