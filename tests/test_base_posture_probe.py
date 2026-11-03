from pathlib import Path
import pytest
from scripts.training.run_base_posture_probe import checked_cases, packet_builder
from mirrorcoach.repaired_run import sha


def test_case_selection_preserves_order_and_rejects_other_roles():
    packet={'records':[dict(id=k,official_role='training_pool',local_role='fit') for k in ('a','b')]}
    assert [r['id'] for r in checked_cases(packet,['b','a'])]==['b','a']
    with pytest.raises(ValueError): checked_cases(packet,['a','a'])
    packet['records'][0]['official_role']='sealed_final'
    with pytest.raises(ValueError): checked_cases(packet,['a','b'])


def test_builder_extraction_never_executes_main_and_checks_hash(tmp_path):
    source=tmp_path/'builder.py'
    source.write_text("raise RuntimeError('top level must not run')\ndef main():\n    raise RuntimeError('training must not run')\n    def new_batch(x):\n        return x+offset\n")
    scope={'offset':3}
    assert packet_builder(source,sha(source),scope)(4)==7
    with pytest.raises(ValueError):packet_builder(source,'wrong',scope)
