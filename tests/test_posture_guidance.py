import copy

import pytest

from mirrorcoach.posture_guidance import FEATURES,PostureGuidance,fit_guidance,measure_cycle
from mirrorcoach.reference import KEYS


def sample(knee=80.,balance=-10.):
    return {'features_degrees':dict(zip(FEATURES,[knee,knee,balance,balance])),
            'support_window_spans_degrees':{k:2. for k in FEATURES}}


def guidance():
    return PostureGuidance(fit_guidance([{'id':'accepted','video_sha256':'a','measurements':[sample()]}]))


def test_specific_reinforcement_and_directional_coaching_are_not_global_form_verdicts():
    runtime=guidance()
    result=runtime.suggest(sample())
    assert result['status']=='reference_range_reinforcement' and result['candidate_text']
    assert result['corrective'] is False and 'spinal shape' in result['not_assessed']
    knee=runtime.suggest(sample(knee=40.));assert knee['corrective'] and 'more knee bend' in knee['candidate_text']
    hips=runtime.suggest(sample(balance=30.));assert hips['corrective'] and 'hips and knees' in hips['candidate_text']
    assert 'research_draft' in hips['validation_status']


def test_unequal_or_unsupported_evidence_never_gets_generic_positive_reassurance():
    runtime=guidance();asymmetric=sample();asymmetric['features_degrees']['left_knee_bend']=30.
    assert runtime.suggest(asymmetric)['status']=='reference_difference_needs_context'
    assert runtime.suggest(sample(knee=-1.))['candidate_text'] is None
    assert runtime.suggest(None)['candidate_text'] is None
    bad=sample();bad['features_degrees']['left_knee_bend']=float('nan')
    assert runtime.suggest(bad)['status']=='invalid_features'


def fixture():
    rows=[]
    for i in range(17):
        low=6<=i<=10
        values=[90,90,100,100] if low else [170]*4
        rows.append({'seconds':i/16,**dict(zip(KEYS,values)),**{k.replace('_degrees','_visibility'):.9 for k in KEYS}})
    record={'fully_bounded_cycle':True,'generated_at':1.,'refined_boundaries':{'descent_start':0.,'bottom_reached':.4375,'ascent_start':.5625,'standing_reached':1.}}
    return rows,record


def test_person_neutral_offset_clock_scaling_and_future_frames_do_not_change_features():
    rows,record=fixture();original=measure_cycle(rows,record)
    assert original['features_degrees']==sample()['features_degrees']
    shifted=[{**r,**{k:r[k]+3. for k in KEYS}} for r in rows]
    assert measure_cycle(shifted,record)['features_degrees']==original['features_degrees']
    scaled=[{**r,'seconds':r['seconds']*1.5} for r in rows];changed=copy.deepcopy(record);changed['generated_at']*=1.5
    changed['refined_boundaries']={k:v*1.5 for k,v in changed['refined_boundaries'].items()}
    assert measure_cycle(scaled,changed)['features_degrees']==original['features_degrees']
    assert measure_cycle(rows+[{**rows[-1],'seconds':2.,'left_knee_degrees':0.}],record)==original


def test_bilateral_swap_preserves_cue_and_poor_visibility_or_stale_cycle_abstains():
    rows,record=fixture();runtime=guidance();original=measure_cycle(rows,record)
    swapped=[{**r,**dict(zip(KEYS,[r[KEYS[i]] for i in (1,0,3,2)]))} for r in rows]
    assert runtime.suggest(measure_cycle(swapped,record))['status']==runtime.suggest(original)['status']
    rows[8]['left_knee_visibility']=.1
    assert measure_cycle(rows,record) is None
    good,_=fixture();assert measure_cycle(good,{**record,'generated_at':2.}) is None


def test_component_feedback_does_not_require_hip_match_or_imply_complete_form():
    model=fit_guidance([{'id':'accepted','video_sha256':'a','measurements':[sample()]}])
    scoped=copy.deepcopy(model);scoped['feedback_policy']='feature_scoped';runtime=PostureGuidance(scoped)
    lower_hip=sample(balance=-40.)
    assert PostureGuidance(model).suggest(lower_hip)['status']=='reference_difference_needs_context'
    result=runtime.suggest(lower_hip)
    assert result['status']=='reference_range_reinforcement' and result['supported_component']=='bilateral knee-bend range'
    assert 'unresolved' in result['hip_pattern_assessment']
    assert runtime.suggest(sample(knee=30.))['status']=='reference_knee_bend_suggestion'
    coordination=runtime.suggest(sample(balance=40.))
    assert coordination['status']=='reference_coordination_suggestion'
    assert 'hip-to-knee' in coordination['supported_component']


def test_one_compatible_reference_prevents_correction_toward_another():
    model=fit_guidance([{'id':'first','video_sha256':'a','measurements':[sample()]},
                        {'id':'valid-variation','video_sha256':'b','measurements':[sample(balance=40.)]}])
    model['feedback_policy']='feature_scoped'
    result=PostureGuidance(model).suggest(sample(balance=40.))
    assert result['corrective'] is False and result['status']=='reference_range_reinforcement'


def test_pooled_range_is_scoped_and_large_side_difference_is_not_reassured():
    a=sample();a['features_degrees']['right_knee_bend']=84.
    b=sample();b['features_degrees']['left_knee_bend']=84.
    model=fit_guidance([{'id':'accepted','video_sha256':'a','measurements':[a,b]}],pooled_knee=True)
    model['feedback_policy']='feature_scoped';runtime=PostureGuidance(model)
    query=sample();query['features_degrees'].update(left_knee_bend=76.,right_knee_bend=84.)
    result=runtime.suggest(query)
    assert result['status']=='reference_range_reinforcement'
    assert result['supported_component']=='mean knee-bend excursion' and 'true left-right symmetry' in result['not_assessed']
    query['features_degrees'].update(left_knee_bend=40.,right_knee_bend=120.)
    assert runtime.suggest(query)['status']!='reference_range_reinforcement'


def test_measurement_coverage_can_transfer_without_mixing_posture_targets():
    first=sample();second=sample(knee=40.)
    second['features_degrees'].update(left_knee_bend=30.,right_knee_bend=50.)
    sources=[{'id':'first','video_sha256':'a','measurements':[first]},
             {'id':'second','video_sha256':'b','measurements':[second]}]
    model=fit_guidance(sources,pooled_knee=True,shared_measurement_quality=True);model['feedback_policy']='feature_scoped'
    runtime=PostureGuidance(model);query=sample();query['features_degrees'].update(left_knee_bend=72.5,right_knee_bend=87.5)
    result=runtime.suggest(query)
    assert result['status']=='reference_range_reinforcement' and result['reference_source_id']=='first'
    assert 'true left-right symmetry' in result['not_assessed']
    query['features_degrees'].update(left_knee_bend=20.,right_knee_bend=140.)
    assert runtime.suggest(query)['status']!='reference_range_reinforcement'
    query['features_degrees'].update(left_knee_bend=1.,right_knee_bend=26.)
    assert runtime.suggest(query)['status']=='side_comparison_uncertain'


def test_posture_and_tempo_share_past_only_completed_cycle_evidence():
    from scripts.replay_coaching_components import replay
    rows,record=fixture();ref={'times':[r['seconds'] for r in rows],'poses':[tuple((170-r[k])/100 for k in KEYS) for r in rows],
                             'top':[170]*4,'scales':[100]*4,'boundaries':record['refined_boundaries']}
    motion={'reference':ref,'top_settle_seconds':0.,'segmentation':{'minimum_turn_excursion':.1}}
    bank={'phase':'standing','reference_seconds':0.,'mean':[170]*4,'precision':[[float(i==j) for j in range(4)] for i in range(4)]}
    posture={'feature_keys':list(KEYS),'banks':[{**bank,'phase':p} for p in ('standing','descent','bottom_hold','ascent')]}
    profile=fit_guidance([{'id':'accepted','video_sha256':'a','measurements':[sample()]}])
    result=replay(rows,motion,posture,guidance_profile=profile);runtime=PostureGuidance(profile)
    assert result['records']
    for observed in result['records']:
        if observed['fully_bounded_cycle']:assert observed['posture_guidance_draft']==runtime.suggest(measure_cycle(rows,observed))
    for end in (12,16):
        prefix=replay(rows[:end],motion,posture,guidance_profile=profile,finalize=False)
        assert prefix['records']==[r for r in result['records'] if r['generated_at']<=rows[end-1]['seconds']]
