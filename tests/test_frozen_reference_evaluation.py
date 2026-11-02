import hashlib
import json
import sys

import pytest

from scripts.evaluate_frozen_reference import main
from test_positive_reference import sample, rows


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture
def evaluation(tmp_path,monkeypatch):
    def write(name,value):
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value));return p
    contract={'mediapipe':'fixture','configuration':{},'model_assets':{}}
    bank=sample('ref','mmfit-w16')
    write('benchmarks/offline-results/DC-035/reproduced/expanded-provisional-memory.json',{'samples':[bank]})
    model=write('benchmarks/offline-results/DC-019/motion-model.json',{'feature_contract':{'extractor':contract}})
    features=write('features.json',rows())
    world=write('world.json',{'frames':11,'contract':{'video_sha256':'queryvideo',**contract}})
    trace=write('trace.json',{'video_sha256':'queryvideo','query_feature_sha256':digest(features),'motion_model_sha256':digest(model),'frames':11,
                            'prefix_checks_passed':True,'partial_at_stream_end':None,'records':[{'fully_bounded_cycle':True,'generated_at':1.,
                            'refined_boundaries':{'descent_start':0.,'bottom_reached':.5,'ascent_start':.5,'standing_reached':1.}}]})
    gate=write('gate.json',{'video_sha256':'queryvideo','required_body_joints_visible':True,'context_observed_match':True,'view_description':'fixture_view'})
    lock=write('lock.json',{'hashes':{'benchmarks/offline-results/DC-019/motion-model.json':digest(model)},'metric':'bilateral_mean'})
    output=tmp_path/'result.json'
    argv=['evaluate_frozen_reference.py','--root',str(tmp_path),'--lock',str(lock),'--features',str(features),'--world-report',str(world),'--trace',str(trace),'--visual-gate',str(gate),'--output',str(output)]
    monkeypatch.setattr(sys,'argv',argv)
    return {'root':tmp_path,'features':features,'world':world,'trace':trace,'gate':gate,'lock':lock,'model':model,'output':output}


def test_frozen_evaluation_outputs_descriptions_without_fitting_and_refuses_overwrite(evaluation):
    main();v=json.loads(evaluation['output'].read_text())
    assert v['eligible_cycle_samples']==1 and v['reload_checks']==2
    assert not v['query_added_to_bank'] and not v['threshold_selected']
    assert v['correctness_accuracy'] is None
    assert v['evaluation_role_after_run']=='consumed_validation_not_future_untouched_test'
    with pytest.raises(FileExistsError):main()


@pytest.mark.parametrize('change,reason',[('model','Frozen input/code changed'),('features','Feature identity mismatch'),('gate','Query identity mismatch')])
def test_changed_frozen_or_query_inputs_reject_before_output(evaluation,change,reason):
    p=evaluation[change]
    if change=='model':p.write_text(p.read_text()+' ')
    elif change=='features':p.write_text(p.read_text()+' ')
    else:
        v=json.loads(p.read_text());v['video_sha256']='another-video';p.write_text(json.dumps(v))
    with pytest.raises(ValueError,match=reason):main()
    assert not evaluation['output'].exists()


def test_unknown_observed_context_abstains_without_changing_reference(evaluation):
    p=evaluation['gate'];v=json.loads(p.read_text());v['context_observed_match']=False;p.write_text(json.dumps(v))
    main();v=json.loads(evaluation['output'].read_text())
    assert all(b['scored_cycles']==0 and b['abstained_cycles']==1 for b in v['banks'].values())


def test_low_visibility_cycle_is_rejected_instead_of_forced_score(evaluation):
    p=evaluation['features'];v=json.loads(p.read_text());v[5]['left_knee_visibility']=.1;p.write_text(json.dumps(v))
    t=evaluation['trace'];v=json.loads(t.read_text());v['query_feature_sha256']=digest(p);t.write_text(json.dumps(v))
    main();v=json.loads(evaluation['output'].read_text())
    assert v['eligible_cycle_samples']==0 and len(v['rejected_cycles'])==1
