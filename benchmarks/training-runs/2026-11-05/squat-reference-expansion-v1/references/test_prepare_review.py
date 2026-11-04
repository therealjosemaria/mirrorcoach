import copy
import importlib.util
import json
from pathlib import Path
import pytest

HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('prepare_reference_review',HERE/'prepare_review.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def plan():
    return json.loads((HERE/'REVIEW_PLAN.json').read_text())


def test_frozen_plan_has_twelve_training_pool_sources_and_72_samples():
    rows=module.validate(plan())
    assert sum(len(r['sample_times_seconds']) for r in rows)==72


@pytest.mark.parametrize('change', ['role','time','duration','source_count'])
def test_rejects_out_of_scope_or_unbounded_preparation(change):
    value=copy.deepcopy(plan())
    if change=='role':value['sources'][0]['batch_role']='development_test'
    if change=='time':value['sources'][0]['sample_times_seconds'][0]=-1
    if change=='duration':value['sources'][0]['review_ranges_seconds']=[[0,31]]
    if change=='source_count':value['sources'].pop()
    with pytest.raises(AssertionError):module.validate(value)
