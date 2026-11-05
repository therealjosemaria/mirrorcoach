import copy
import json
from pathlib import Path
import sys

import pytest

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from build_eval_packet import CONTEXT,build_packet
from score_candidate import independent_regions,score_features


def inputs():
    panel=json.loads((HERE/'SOURCE_PANEL.json').read_text())
    facing=json.loads((HERE/'FACING_ADMISSION.json').read_text())
    split=json.loads((HERE.parents[2]/'2026-11-03/family-split-v4.json').read_text())
    return panel,facing,split


def packet():
    return build_packet(*inputs(),verify_images=False)


def snapshot():
    return dict(rows=[dict(id='ref-'+str(i),source_id='source-'+str(i),family='fit-'+str(i),
               context=CONTEXT,position='bottom',features=[0,0,0,0],torso_degrees=25,
               sensitivity_degrees=0) for i in range(3)],
      scaling=[dict(active=True,spread=1) for _ in range(4)],
      calibration=dict(class_distance_limits={CONTEXT:dict(bottom=100)},slack_degrees={CONTEXT:0}))


class SyntheticModel:
    """Deterministic API stub only. No reference fit, ML runtime or source pixels."""
    def __init__(self,no_actual_posture=False):self.calls=0;self.no_actual_posture=no_actual_posture
    def predict_position(self,query):
        assert 'position' not in query and 'expected_outcome' not in query
        self.calls+=1
        pos={0:'standing',1:'bottom',2:'neutral'}[query['features'][0]]
        return dict(position=pos,admitted=pos!='neutral' and not self.no_actual_posture)
    def assess_bottom(self,query):
        if not 0<=query['torso_degrees']<90:raise ValueError('Synthetic out-of-profile measurement')
        if query['torso_degrees']>25:
            return dict(outcome='adjustment',message='Lift your chest a little.',direction='less_forward_lean')
        return dict(outcome='affirmation',message='Good. Keep your chest lifted.')


def features(p,*,outliers=True):
    rows=[]
    for case in p['rows']:
        row={k:case[k] for k in ('id','source_id','family','source_role','context','facing','position','source_seconds')}
        row.update(usable=True,features=[{'standing':0,'bottom':1,'neutral':2}[case['position']],0,0,0],
                   torso_degrees=40 if outliers and not case['score_posture'] else 25,sensitivity_degrees=0)
        rows.append(row)
    return dict(rows=rows)


def acceptance():
    return json.loads((HERE/'EVALUATION_CONTRACT.json').read_text())['acceptance']


def test_adapter_preserves_exact_source_roles_and_crop():
    p=packet();assert len(p['rows'])==46 and p['accepted_bottom_denominator']==24
    assert {r['source_role'] for r in p['rows']}=={'validation'}
    school=[r for r in p['rows'] if r['source_id']=='0KtrNQre5rQ']
    assert len(school)==12
    assert all(r['transform']['crop_xywh_native']==[225,30,270,410] for r in school)
    get=next(r for r in p['rows'] if r['source_id']=='DlS-GAF8Edg' and r['source_seconds']==27)
    assert get['facing']=='image_left'
    assert all(r['fit_role']=='evaluation' for r in p['rows'])


def test_adapter_rejects_role_family_and_facing_corruption():
    panel,facing,split=inputs();split=copy.deepcopy(split)
    next(r for r in split['roles'] if r['source_id']=='DlS-GAF8Edg')['assigned_role']='training_pool'
    with pytest.raises(ValueError):build_packet(panel,facing,split,verify_images=False)
    panel,facing,split=inputs();facing['records'][panel['records'][0]['id']]['family_id']='other'
    with pytest.raises(ValueError):build_packet(panel,facing,split,verify_images=False)
    panel,facing,split=inputs();facing['records'][panel['records'][0]['id']]['facing']='unknown'
    with pytest.raises(ValueError):build_packet(panel,facing,split,verify_images=False)


def test_synthetic_complete_metrics_and_separate_cycle_status():
    p=packet();m=SyntheticModel();score=score_features(p,features(p),m,snapshot(),acceptance())
    assert m.calls==46 and score['panel_passed']
    assert score['known_bottom']['affirmation_cases']==24 and score['known_bottom']['affirmation_accuracy']==1
    assert score['actual_pipeline']['position_accuracy']==1
    assert score['real_guidance']['cases']==4 and score['real_guidance']['families']==2
    assert score['target_relative_direction']['correct']==4
    assert not score['cycle_passed'] and not score['protected_regressions_verified']


def test_source_admitted_missing_features_remain_in_denominator():
    p=packet();f=features(p);first=next(r for r in f['rows'] if r['position']=='bottom')
    first.update(usable=False,reason='synthetic missing pose')
    result=score_features(p,f,SyntheticModel(),snapshot(),acceptance())
    assert result['known_bottom']['source_admitted']==24
    assert result['known_bottom']['affirmation_accuracy']==23/24
    assert result['actual_pipeline']['missing_predictions']==1


def test_no_real_global_outlier_is_explicit_coverage_gap():
    p=packet();result=score_features(p,features(p,outliers=False),SyntheticModel(),snapshot(),acceptance())
    assert result['real_guidance']['cases']==0 and result['real_guidance']['coverage_gap']
    assert result['known_bottom']['affirmation_accuracy']==1 and not result['panel_passed']
    assert result['checks']['real_guidance_coverage'] is False


def test_pipeline_posture_report_does_not_add_unfrozen_acceptance_gate():
    p=packet();result=score_features(p,features(p),SyntheticModel(no_actual_posture=True),snapshot(),acceptance())
    assert result['known_bottom']['affirmation_accuracy']==1
    assert result['pipeline_affirmation_informative_not_separate_gate']==0
    assert result['panel_passed'] and result['cycle_passed'] is False
    assert all(not r['actual_pipeline_correct'] for r in result['real_guidance']['records'])


def test_feature_provenance_mismatch_and_duplicate_rejected():
    p=packet();f=features(p);f['rows'][0]['source_role']='training_pool'
    with pytest.raises(ValueError):score_features(p,f,SyntheticModel(),snapshot(),acceptance())
    f=features(p);f['rows'].append(f['rows'][0])
    with pytest.raises(ValueError):score_features(p,f,SyntheticModel(),snapshot(),acceptance())


def test_independent_oracle_uses_snapshot_not_candidate_intervals():
    q=dict(features=[0,0,0,0],family='heldout',context=CONTEXT,torso_degrees=40,sensitivity_degrees=0)
    assert independent_regions(snapshot(),q)['direction']=='less_forward'
    s=snapshot();s['rows'][0]['torso_interval']=[10,50]
    assert independent_regions(s,q)['outcome']=='affirmation'
    s=snapshot();s['calibration']['class_distance_limits'][CONTEXT]['bottom']=.1
    assert independent_regions(s,dict(q,features=[5,5,5,5]))['admitted'] is False


def test_invalid_bottom_measurement_is_miss_not_abort_or_dropped_case():
    p=packet();f=features(p);row=next(r for r in f['rows'] if r['position']=='bottom')
    row['torso_degrees']=-2
    result=score_features(p,f,SyntheticModel(),snapshot(),acceptance())
    assert result['known_bottom']['affirmation_accuracy']==23/24
    assert result['known_bottom']['source_admitted']==24
    assert result['actual_pipeline']['position_accuracy']==1
    record=next(r for r in result['decisions'] if r['id']==row['id'])
    assert record['known_bottom']['outcome'] is None
    assert record['independent_oracle']['admitted'] is False
