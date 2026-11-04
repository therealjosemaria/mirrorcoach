import copy
import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('native_reference_prep',Path(__file__).with_name('prepare_native.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def plan():
    return {'image_inference_authorized':False,'new_model_calls':0,'maximum_candidate_inputs':66,'sources':[{'source_id':'reference','batch_role':'reference_development','assigned_role':'training_pool','times':[1,2],'frozen_review_times':[1,2,3]}]}

def test_timestamp_selection_preserves_source_indices():
    assert m.select_indices([0,.1,.2,.3],[.1,.25])==[1,3]
    assert m.select_indices([0,.1,.2],[.10000000001])==[1]

def test_timestamp_failure_does_not_guess_or_duplicate():
    for pts,times in [([0,.1],[.2]),([0,.1],[.01,.02]),([0,0],[0]),([0,float('nan')],[0])]:
        with pytest.raises(ValueError):m.select_indices(pts,times)

def test_only_frozen_reference_inputs_allowed():
    assert len(m.validate(plan()))==1
    for field,value in [('assigned_role','final_test'),('batch_role','development_test'),('source_id','IHApHfNA2Ag'),('times',[4]),('times',[-1])]:
        p=plan();p['sources'][0][field]=value
        with pytest.raises(ValueError):m.validate(p)

def test_duplicate_sources_and_exceeded_caps_stop():
    p=plan();p['sources']*=2
    with pytest.raises(ValueError):m.validate(p)
    p=plan();p['maximum_candidate_inputs']=1
    with pytest.raises(ValueError):m.validate(p)

def test_inference_authority_not_implied():
    p=plan();p['image_inference_authorized']=True
    with pytest.raises(ValueError):m.validate(p)
