import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("six_infer", Path(__file__).with_name("infer_source.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def plan(tmp_path, index=0):
    path = tmp_path / "packet"
    path.write_bytes(b"hash-fixture")
    report = tmp_path / "preservation.json"
    report.write_text(json.dumps(dict(passed=True)))
    return dict(source_id=module.ORDER[index], frames=3, hz=5, source_times=[1., 1.2, 1.4],
                preservation_report=str(report),
                selected_frame_indices=[0, 2],
                video=str(path), video_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), locked_files={})


def test_source_cannot_run_after_unrun_or_failed_predecessor(tmp_path):
    data = plan(tmp_path, 1)
    with pytest.raises(ValueError, match="Previous"):
        module.validate(data, tmp_path)
    path = tmp_path / ("SCORE-" + module.ORDER[0] + ".json")
    path.write_text(json.dumps(dict(passed=False)))
    with pytest.raises(ValueError, match="Previous"):
        module.validate(data, tmp_path)
    path.write_text(json.dumps(dict(passed=True)))
    assert module.validate(data, tmp_path) == module.ORDER[1]


@pytest.mark.parametrize("change", ["frames", "hz", "times", "hash", "source", "empty", "duplicate", "outside", "regression"])
def test_frozen_scope_budget_and_packet_guards(tmp_path, change):
    data = plan(tmp_path)
    if change == "frames": data["frames"] = 76
    elif change == "hz": data["hz"] = 10
    elif change == "times": data["source_times"][1] = 1.
    elif change == "hash": Path(data["video"]).write_bytes(b"changed")
    elif change == "empty": data["selected_frame_indices"] = []
    elif change == "duplicate": data["selected_frame_indices"] = [0, 0]
    elif change == "outside": data["selected_frame_indices"] = [3]
    elif change == "regression": Path(data["preservation_report"]).write_text(json.dumps(dict(passed=False)))
    else: data["source_id"] = "another-source"
    with pytest.raises(ValueError): module.validate(data, tmp_path)
