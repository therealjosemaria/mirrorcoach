import re

import pytest

from mirrorcoach.actionable_coach import actionable_review,tempo_actions
from mirrorcoach.contextual_coach import compile_contextual_review
from mirrorcoach.tempo_reference import fit_tempo_profile
from test_contextual_coach import reports,target


def profile():
    cycle={'descent':1.,'bottom_hold':0.,'ascent':1.,'total':2.}
    return fit_tempo_profile([{'id':'a','video_sha256':'a','review_record':'a','cycles':[cycle]},
                              {'id':'b','video_sha256':'b','review_record':'b','cycles':[cycle]}])


def diagnostic():
    n,v=reports()
    return compile_contextual_review(n,v,reference_context='marine_full_squat',tempo_target=target())


def test_actions_are_short_specific_and_do_not_read_metrics_or_old_filler():
    r=actionable_review(diagnostic(),profile())
    assert len(r['pt_cues'])<=2 and r['knee_range']['tempo_seconds']['descent']==.8
    for c in r['action_candidates']:
        assert len(c['text'].split())<=12 and not re.search(r'\d|seconds|degrees|good range|steady|controlled',c['text'],re.I)
        assert c['action_id'] and c['kind'] and c['evidence']
    assert 'back straight' not in r['narration'].lower()


@pytest.mark.parametrize('phase,value,expected', [('descent',.4,'lower_slower'),('descent',2.,'lower_quicker'),('ascent',.4,'stand_slower'),('ascent',2.,'stand_quicker')])
def test_direction_names_the_phase_and_changes_the_right_way(phase,value,expected):
    d={'descent':1.,'bottom_hold':0.,'ascent':1.,'total':2.};d[phase]=value;d['total']=sum(d[k] for k in ('descent','bottom_hold','ascent'))
    cues,details=tempo_actions(d,profile());assert cues[0]['action_id']==expected
    assert details['status']=='reference_adjustment_proposed'


def test_accepted_pace_and_missing_timing_do_not_force_a_speed_instruction():
    assert tempo_actions({'descent':1.,'bottom_hold':0.,'ascent':1.,'total':2.},profile())[0]==[]
    assert tempo_actions(None,profile())[0]==[]


def test_unmeasured_or_unclear_parts_do_not_invent_depth_or_back_corrections():
    r=diagnostic();r['knee_range'].update(measurement_status='awaiting_measurement',state='unmeasured');r['posture']['state']='unclear'
    out=actionable_review(r,profile());assert not any(c['component'] in ('knee_range','posture','tempo') for c in out['action_candidates'])


def test_contact_uncertainty_keeps_clear_framing_action_and_never_heel_reassurance():
    r=diagnostic();r['source_boundary_status']='unsupported'
    for key in r['foot_contact']:r['foot_contact'][key]='unclear'
    out=actionable_review(r,profile());assert any(c['action_id']=='frame_feet_floor' for c in out['pt_cues'])
    assert not any(c['action_id'] in ('maintain_whole_foot','heels_down') for c in out['action_candidates'])


def test_specific_depth_heel_and_supported_torso_actions_are_distinct():
    r=diagnostic();r['knee_range']['state']='reference_knee_bend_suggestion';r['foot_contact']['image_left_contact']='visible_heel_lift'
    out=actionable_review(r,profile());assert {c['action_id'] for c in out['pt_cues']}=={'increase_knee_bend','heels_down'}
    cue=next(c for c in out['action_candidates'] if c['component']=='posture')
    assert cue['text']=='Move your hips back as you bend your knees.' and '864563-descent-212' in cue['instruction_source_ids']


def test_non_squat_remains_silent_and_utterance_limit_is_explicit():
    r=diagnostic();r['status']='no_squat_coaching';assert actionable_review(r,profile())['narration']==''
    with pytest.raises(ValueError):actionable_review(diagnostic(),profile(),max_actions=4)
