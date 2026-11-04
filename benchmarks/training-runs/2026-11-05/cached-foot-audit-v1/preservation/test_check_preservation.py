import importlib.util
import json
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('cached_foot_preservation',Path(__file__).with_name('check_preservation.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def test_changed_failed_score_or_message_cannot_be_called_preserved():
    expected={'passed':False,'supported':8,'unsupported':14,'message':'Turn your toes slightly outward.'}
    m.same(expected,dict(expected),'unchanged')
    for changed in [dict(expected,supported=9),dict(expected,passed=True),dict(expected,message='Good. Keep your toes slightly turned outward.')]:
        with pytest.raises(AssertionError,match='Preservation mismatch'):
            m.same(changed,expected,'frozen failed score')


def test_ledger_summary_detects_new_reservations_and_different_sources(tmp_path):
    p=tmp_path/'ledger.jsonl'
    first=[{'type':'call_reserved','source_id':'existing'},{'type':'pose','source_id':'existing'}]
    p.write_text('\n'.join(json.dumps(r) for r in first)+'\n')
    expected=m.ledger_summary(p)
    assert expected=={'record_types':{'call_reserved':1,'pose':1},'pose_source_counts':{'existing':1}}
    p.write_text(p.read_text()+json.dumps({'type':'call_reserved','source_id':'another'})+'\n')
    with pytest.raises(AssertionError,match='Preservation mismatch'):
        m.same(m.ledger_summary(p),expected,'ledger counts')
    p.write_text('\n'.join(json.dumps({**r,'source_id':'another'}) for r in first)+'\n')
    with pytest.raises(AssertionError,match='Preservation mismatch'):
        m.same(m.ledger_summary(p),expected,'ledger sources')
