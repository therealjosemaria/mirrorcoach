from copy import deepcopy
import pytest

from mirrorcoach.coaching_queue import schedule


def event(identity,time,component='stance',outcome='affirmation',message='Keep that stance.',duration=2,**extra):
    return dict(id=identity,component=component,outcome=outcome,message=message,
                evidence_time=time,duration_seconds=duration,**extra)


def test_simultaneous_adjustment_precedes_praise_and_pause_is_respected():
    rows=[event('praise',0),event('adjust',0,'feet','adjustment','Turn your feet slightly out.')]
    result=schedule(rows,0,20)
    assert [r['id'] for r in result['scheduled']]==['adjust','praise']
    assert result['scheduled'][1]['start']==pytest.approx(3.6)
    assert result['scheduled'][1]['start']-result['scheduled'][0]['end']>=1.6


def test_new_adjustment_during_speech_waits_without_interrupting_then_beats_queued_praise():
    rows=[event('ongoing',0,'hips',duration=4),event('queued',.1),
          event('later-adjustment',1,'feet','adjustment','Widen your feet.')]
    result=schedule(rows,0,20)
    assert [r['id'] for r in result['scheduled']]==['ongoing','later-adjustment','queued']
    assert result['scheduled'][0]['end']==4
    assert result['scheduled'][1]['start']==pytest.approx(5.6)


def test_duplicate_praise_does_not_lose_changed_outcome():
    rows=[event('first',0),event('repeat',.2),event('changed',1,outcome='adjustment',message='Widen your feet.')]
    result=schedule(rows,0,20)
    assert [r['id'] for r in result['scheduled']]==['first','changed']
    assert [(r['id'],r['reason']) for r in result['discarded']]==[('repeat','duplicate')]


def test_fresh_matching_evidence_cancels_pending_correction_even_if_praise_is_duplicate():
    rows=[event('praise',0),event('pending',.2,outcome='adjustment',message='Widen your feet.'),event('matched-again',1)]
    result=schedule(rows,0,20)
    assert [r['id'] for r in result['scheduled']]==['praise']
    assert {r['id']:r['reason'] for r in result['discarded']}=={'pending':'superseded','matched-again':'duplicate'}


def test_queued_duplicate_refreshes_evidence_age_without_extra_utterance():
    rows=[event('busy',0,'hips',duration=5),event('old',.1),event('fresh',4)]
    result=schedule(rows,0,20,pause_seconds=0,max_age_seconds=2)
    assert [r['id'] for r in result['scheduled']]==['busy','fresh']
    # Old evidence expired before the refresh arrived;it is audited as stale.
    assert result['discarded'][0]['reason']=='stale'
    refreshed=schedule([event('busy',0,'hips',duration=3),event('old',.1),event('fresh',1)],0,20)
    assert next(r for r in refreshed['discarded'] if r['id']=='old')['reason']=='refreshed'
    assert [r['id'] for r in refreshed['scheduled']]==['busy','fresh']


def test_stale_context_and_exercise_end_are_distinct_drops():
    rows=[event('busy',0,'hips',duration=4),event('stale',.1),event('expired',.2,'feet',valid_until=3),
          event('too-long',8,'torso',duration=4),event('outside',11,'other')]
    result=schedule(rows,0,10,pause_seconds=0,max_age_seconds=2)
    assert {r['id']:r['reason'] for r in result['discarded']}=={
        'stale':'stale','expired':'context_expired','too-long':'cannot_finish_before_exercise_end','outside':'outside_exercise'}


def test_context_must_allow_entire_utterance_and_exact_end_boundary_is_allowed():
    result=schedule([event('short-context',0,duration=3,valid_until=2)],0,10)
    assert not result['scheduled']
    assert result['discarded'][0]['reason']=='cannot_finish_before_context_expiry'
    result=schedule([event('fits',0,duration=2,valid_until=2)],0,2)
    assert result['scheduled'][0]['end']==2


def test_unsorted_input_is_causal_and_original_evidence_is_preserved():
    rows=[event('second',2,'feet',duration=1),event('first',0,duration=1)]
    old=deepcopy(rows);result=schedule(rows,0,20)
    assert [r['id'] for r in result['scheduled']]==['first','second']
    assert rows==old and result['raw_events']==old
    result['raw_events'][0]['message']='changed'
    assert rows==old
    assert schedule([],0,1)==dict(scheduled=[],discarded=[],raw_events=[])


@pytest.mark.parametrize('change',[
    {'evidence_time':float('nan')},{'duration_seconds':0},{'duration_seconds':-1},
    {'duration_seconds':float('inf')},{'outcome':'unknown'},{'message':' '},
    {'component':''},{'valid_until':-1},{'evidence_time':True},
])
def test_invalid_events_are_rejected(change):
    row=event('one',0);row.update(change)
    with pytest.raises(ValueError):schedule([row],0,10)


@pytest.mark.parametrize('start,end,pause,age',[(0,0,1,12),(2,1,1,12),(0,10,-1,12),(0,10,1,-1),(0,float('inf'),1,12)])
def test_invalid_context_is_rejected(start,end,pause,age):
    with pytest.raises(ValueError):schedule([],start,end,pause,age)


def test_missing_fields_and_reused_id_are_rejected():
    with pytest.raises(ValueError):schedule([{}],0,10)
    with pytest.raises(ValueError):schedule([event('same',0),event('same',1)],0,10)


def test_caller_metadata_is_preserved_in_raw_audit_without_keyword_collisions():
    row=event('metadata',0,start='original label',reason='source evidence',valid_until=1)
    result=schedule([row],0,10)
    assert result['raw_events'][0]==row
    assert result['discarded'][0]['reason']=='cannot_finish_before_context_expiry'
    assert result['discarded'][0]['start']=='original label'
