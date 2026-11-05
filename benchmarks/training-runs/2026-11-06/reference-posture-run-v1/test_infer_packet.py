import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('reference_infer',Path(__file__).with_name('infer_packet.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def test_cache_requires_exact_packet_and_ledger_hash(tmp_path):
    packet=tmp_path/'packet.json';ledger=tmp_path/'raw.jsonl'
    packet.write_text(json.dumps({'rows':[{'id':'a','image_sha256':'pixels','size':[10,20]}]}))
    ledger.write_text(json.dumps({'id':'a','image_points':None})+'\n')
    report={'packet':str(packet),'packet_sha256':mod.sha(packet),'raw_ledger_path':str(ledger),'raw_ledger_sha256':mod.sha(ledger)}
    (tmp_path/'first-FEATURES.json').write_text(json.dumps(report))
    cache=mod.exact_caches(tmp_path)
    assert ('a','pixels',(10,20)) in cache
    assert ('a','changedpixels',(10,20)) not in cache
    ledger.write_text('changed')
    with pytest.raises(ValueError,match='changed'):mod.exact_caches(tmp_path)


def test_official_source_roles_and_sealed_final_guard():
    split={'roles':[{'source_id':'fit','source_family_id':'family','assigned_role':'training_pool'},
                    {'source_id':'val','source_family_id':'other','assigned_role':'validation'},
                    {'source_id':'sealed','source_family_id':'last','assigned_role':'final_test'}]}
    row={'source_id':'fit','family':'family','source_role':'training_pool','fit_role':'fit'}
    mod.validate_roles([row],split)
    mod.validate_roles([dict(row,source_id='val',family='other',source_role='validation',fit_role='evaluation')],split)
    for bad in [dict(row,source_id='sealed'),dict(row,source_role='validation'),dict(row,family='other'),
                dict(row,source_id='val',family='other',source_role='validation')]:
        with pytest.raises(ValueError):mod.validate_roles([bad],split)
