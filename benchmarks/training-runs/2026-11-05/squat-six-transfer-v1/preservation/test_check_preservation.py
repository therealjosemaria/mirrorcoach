import hashlib
import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('cached_preservation',Path(__file__).with_name('check_preservation.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def test_canonical_preserves_values_across_json_tuple_representation():
    m.same({'vector':(1.,2.)},{'vector':[1.,2.]},'representation')
    with pytest.raises(AssertionError,match='Protected output changed'):
        m.same({'message':'affirmation'},{'message':'correction'},'changedwords')

def test_protected_file_mutation_stops_before_cached_replay(tmp_path):
    p=tmp_path/'fixture';p.write_text('frozen')
    frozen={str(p):hashlib.sha256(p.read_bytes()).hexdigest()}
    m.verify_files(frozen)
    p.write_text('changed')
    with pytest.raises(AssertionError,match='Protected file changed'):m.verify_files(frozen)

def test_nonfinite_expected_values_are_not_silently_canonicalized():
    with pytest.raises(ValueError):m.canonical({'value':float('nan')})
