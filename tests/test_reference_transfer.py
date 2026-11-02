import copy
import importlib.util
from pathlib import Path

import pytest

from mirrorcoach.reference import KEYS

spec=importlib.util.spec_from_file_location('transfer',Path(__file__).parents[1]/'scripts/evaluate_reference_transfer.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def contracts():
    extractor={'mediapipe':'fixture','configuration':{'smooth':True},'model_assets':{'pose':'sha'},'video_sha256':'reference'}
    model={'feature_contract':{'keys':list(KEYS),'extractor':extractor}}
    query={'contract':{**copy.deepcopy(extractor),'video_sha256':'query'}}
    return model,query


def test_transfer_requires_matching_extractor_but_different_recording():
    model,query=contracts();m.validate_contract(model,query)
    query['contract']['video_sha256']='reference'
    with pytest.raises(ValueError):m.validate_contract(model,query)


@pytest.mark.parametrize('field',['mediapipe','configuration','model_assets'])
def test_transfer_rejects_detector_model_or_preprocessing_drift(field):
    model,query=contracts();query['contract'][field]='different'
    with pytest.raises(ValueError):m.validate_contract(model,query)
