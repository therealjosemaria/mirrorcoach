"""Archive integrity checks are software checks, not model-quality evidence."""
import hashlib
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('archive_verifier', Path(__file__).parents[1] / 'scripts/verify_training_archive.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_archive_hash_detects_tampering(tmp_path):
    path = tmp_path / 'evidence.json'
    path.write_bytes(b'{"result":"rejected"}')
    expected = hashlib.sha256(path.read_bytes()).hexdigest()
    assert module.verify_record(tmp_path, 'evidence.json', expected) is None
    path.write_bytes(b'{"result":"promoted"}')
    assert module.verify_record(tmp_path, 'evidence.json', expected) == 'SHA-256 mismatch'


def test_archive_verifier_rejects_escape_and_missing_file(tmp_path):
    assert module.verify_record(tmp_path, '../outside', 'unused') == 'path escapes repository'
    assert module.verify_record(tmp_path, 'missing', 'unused') == 'missing archived file'
