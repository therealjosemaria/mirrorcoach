import copy
import importlib.util
from pathlib import Path

import pytest

from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import KEYS
from mirrorcoach.tempo_reference import TempoReference,fit_tempo_profile

spec=importlib.util.spec_from_file_location('accepted_fit',Path(__file__).parents[1]/'scripts/fit_accepted_patterns.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def sources():
    return [{'id':'one','video_sha256':'a','review_record':'review-a','cycles':[{'descent':1.,'bottom_hold':0.,'ascent':1.,'total':2.}]*4},
            {'id':'two','video_sha256':'b','review_record':'review-b','cycles':[{'descent':2.,'bottom_hold':0.,'ascent':2.,'total':4.}]*10}]


def test_recording_balanced_statistics_not_frame_or_cycle_balanced():
    data=sources();model=fit_tempo_profile(data)
    assert model['statistics']['descent']['mean_seconds']==pytest.approx(1.5)
    assert model['statistics']['descent']['descriptive_sd_seconds']==pytest.approx(.5)
    data[1]['cycles']*=5
    assert fit_tempo_profile(data)['statistics']['total']['mean_seconds']==pytest.approx(3.)
    result=TempoReference(model).describe({'descent':3.,'bottom_hold':0.,'ascent':3.,'total':6.})
    assert result['status']=='descriptive_comparison_only'
    assert result['metrics']['descent']['within_observed_training_range'] is False
    assert result['metrics']['bottom_hold']['descriptive_standard_deviations_from_mean'] is None
    assert 'probability' not in result and 'correct' not in result


@pytest.mark.parametrize('value',[None,float('nan'),float('inf'),-1.,True,'1'])
def test_incomplete_or_invalid_tempo_abstains(value):
    model=fit_tempo_profile(sources())
    assert TempoReference(model).describe({'descent':value,'bottom_hold':0.,'ascent':1.,'total':2.})['metrics'] is None


def test_nonadditive_duration_and_duplicate_recording_rejected():
    data=sources();data[0]['cycles'][0]={**data[0]['cycles'][0],'total':3.}
    with pytest.raises(ValueError):fit_tempo_profile(data)
    data=sources();data[1]['video_sha256']='a'
    with pytest.raises(ValueError):fit_tempo_profile(data)


def test_preserves_original_banks_and_only_adds_approved_source():
    bank={'phase':'standing','reference_seconds':0.,'mean':[170.]*4,
          'precision':[[float(i==j) for j in range(4)] for i in range(4)]}
    baseline={'feature_keys':list(KEYS),'banks':[bank],'training':{'source_video_sha256':'a'}}
    saved=copy.deepcopy(baseline)
    added={**copy.deepcopy(bank),'source_id':'mmfit-w16','mean':[160.]*4}
    review={'id':'mmfit-w16','sha256':'b','role':'accepted_reference_development'}
    candidate=module.extend_model(baseline,[added],review)
    assert baseline==saved
    assert {k:v for k,v in candidate['banks'][0].items() if k!='source_id'}==bank
    row={**dict(zip(KEYS,[160.]*4)),**{k.replace('_degrees','_visibility'):.9 for k in KEYS}}
    old=PostureReference(baseline).score(row,'standing');new=PostureReference(candidate).score(row,'standing')
    assert new['distance']==0<old['distance']
    assert new['reference_source_id']=='mmfit-w16'
    with pytest.raises(ValueError):module.extend_model(baseline,[added],{**review,'role':'accepted_evaluation_only'})


def test_training_admission_requires_review_and_identity():
    world={'contract':{'video_sha256':'a'}};replay={'video_sha256':'a'}
    review={'role':'accepted_reference_development','posture':'accepted_whole_clip','tempo':'suitable_whole_clip','sha256':'a'}
    module.admit_source(review,world,replay)
    with pytest.raises(ValueError):module.admit_source({**review,'role':'accepted_evaluation_only'},world,replay)
    with pytest.raises(ValueError):module.admit_source(review,world,{'video_sha256':'b'})


def test_archived_stale_timing_cannot_enter_a_new_fit():
    module.check_training_cycle_freshness({'generated_at':2.,'refined_boundaries':{'standing_reached':2.}})
    for end in (1.6875,None,float('nan'),4.):
        with pytest.raises(ValueError):module.check_training_cycle_freshness({'generated_at':3.4375,'refined_boundaries':{'standing_reached':end}})


def test_integrated_tempo_descriptions_are_causal_and_do_not_change_boundaries():
    spec=importlib.util.spec_from_file_location('component_replay',Path(__file__).parents[1]/'scripts/replay_coaching_components.py')
    replay_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(replay_module)
    poses=[(x,)*4 for x in (0.,.2,.6,1.,.6,.2,0.)]
    reference={'times':[i*.1 for i in range(7)],'poses':poses,'top':[170.]*4,'scales':[100.]*4,
               'boundaries':{'descent_start':.1,'bottom_reached':.3,'ascent_start':.4,'standing_reached':.6}}
    motion={'reference':reference,'top_settle_seconds':0.,'segmentation':{'minimum_turn_excursion':.1,'relative_motion':True,'resume_descent':True}}
    bank={'phase':'standing','reference_seconds':0.,'mean':[170.]*4,
          'precision':[[float(i==j) for j in range(4)] for i in range(4)]}
    posture={'feature_keys':list(KEYS),'banks':[{**bank,'phase':phase} for phase in ('standing','descent','bottom_hold','ascent')]}
    rows=[{'seconds':i*.1,**dict(zip(KEYS,[170.-100.*x for x in p])),
           **{k.replace('_degrees','_visibility'):.9 for k in KEYS}} for i,p in enumerate(poses*3)]
    profile=fit_tempo_profile(sources())
    old=replay_module.replay(rows,motion,posture)
    new=replay_module.replay(rows,motion,posture,tempo_profile=profile)
    assert old['records'] and old['outputs']==new['outputs']
    for a,b in zip(old['records'],new['records']):
        assert a=={k:v for k,v in b.items() if k!='accepted_tempo_comparison'}
        if b['fully_bounded_cycle']:assert b['accepted_tempo_comparison']['status']=='descriptive_comparison_only'
    for end in (8,14,20):
        prefix=replay_module.replay(rows[:end],motion,posture,tempo_profile=profile,finalize=False)
        assert prefix['records']==[r for r in new['records'] if r['generated_at']<=rows[end-1]['seconds']]
