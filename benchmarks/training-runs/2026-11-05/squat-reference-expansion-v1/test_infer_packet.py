import hashlib
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("bounded_packet", Path(__file__).with_name("infer_packet.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def plan(tmp_path):
    p = tmp_path / "packet.mp4"
    p.write_bytes(b"hash-guard-fixture-not-a-video")
    return dict(cases=[dict(source_id=i, frames=10, hz=5, source_times=[j/5 for j in range(10)], video=str(p),
                            sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                       for i in ["l83R5PblSMA", "Ul2idJKmpAc"]])


def test_exact_pair_and_asset_hash_are_admitted_before_loading_runtime(tmp_path):
    data = plan(tmp_path)
    assert len(module.validate_plan(data)) == 2
    Path(data["cases"][0]["video"]).write_bytes(b"altered")
    with pytest.raises(ValueError, match="hash mismatch"):
        module.validate_plan(data)


@pytest.mark.parametrize("change", ["source", "cap", "hz", "count", "time_map"])
def test_no_scope_or_call_budget_extension(tmp_path, change):
    data = plan(tmp_path)
    if change == "source": data["cases"][0]["source_id"] = "another-source"
    elif change == "cap": data["cases"][0]["frames"] = 151
    elif change == "hz": data["cases"][0]["hz"] = 30
    elif change == "time_map": data["cases"][0]["source_times"][1] = 0
    else: data["cases"].pop()
    with pytest.raises(ValueError): module.validate_plan(data)
