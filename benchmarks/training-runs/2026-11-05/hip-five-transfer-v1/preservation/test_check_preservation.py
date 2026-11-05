import importlib.util
import json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('hip_only_preservation',Path(__file__).with_name('check_preservation.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def test_cached_guard_never_evaluates_deferred_foot_policy(monkeypatch):
    import mirrorcoach.foot_practice as foot_policy
    def forbidden(*args,**kwargs):
        raise AssertionError('Deferred foot policy must not be evaluated')
    monkeypatch.setattr(foot_policy,'assess',forbidden)
    result=m.check()
    assert result['passed'] and result['puregym_locked_supported']==4
    assert result['foot_feature_calculations']==0
    assert result['foot_calibration_or_descriptor_reruns']==0


def test_old_ledger_change_is_not_hidden_by_record_counts(tmp_path):
    p=tmp_path/'ledger.jsonl'
    rows=[{'type':'call_reserved','source_id':'old'},{'type':'pose','source_id':'old'}]
    p.write_text('\n'.join(json.dumps(r) for r in rows)+'\n')
    before=m.ledger_counts(p)
    p.write_text('\n'.join(json.dumps({**r,'source_id':'changed'}) for r in rows)+'\n')
    after=m.ledger_counts(p)
    assert before['types']==after['types']
    with pytest.raises(AssertionError,match='Preservation mismatch'):
        m.same(after,before,'source identity')
