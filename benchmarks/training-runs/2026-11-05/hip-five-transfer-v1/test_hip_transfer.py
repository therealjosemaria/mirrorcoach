import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


infer = load("hip_infer", "infer_hip.py")
score = load("hip_score", "score_hip.py")


def plan(tmp_path, second=False):
    video, report = tmp_path / "packet", tmp_path / "preserve.json"
    video.write_bytes(b"hash-test-only")
    report.write_text(json.dumps(dict(passed=True)))
    return dict(source_id=infer.ORDER[int(second)], video=str(video),
                video_sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
                preservation_report=str(report), frames=3, hz=5, source_times=[0., .2, .4],
                selected_frame_indices=[0, 1, 2], locked_files={})


def test_order_stops_failure_but_allows_documented_zero_call_ineligibility(tmp_path):
    data = plan(tmp_path, True)
    previous = tmp_path / ("SCORE-" + infer.ORDER[0] + ".json")
    for result in [None, dict(passed=False), dict(status="ineligible", new_pose_calls=1)]:
        if result is not None: previous.write_text(json.dumps(result))
        with pytest.raises(ValueError): infer.validate(data, tmp_path)
    previous.write_text(json.dumps(dict(status="ineligible", new_pose_calls=0)))
    assert infer.validate(data, tmp_path) == infer.ORDER[1]


@pytest.mark.parametrize("kind", ["frames", "source", "hash", "indices", "preservation"])
def test_frozen_bounds_and_inputs(tmp_path, kind):
    data = plan(tmp_path)
    if kind == "frames": data["frames"] = 76
    elif kind == "source": data["source_id"] = "another"
    elif kind == "hash": Path(data["video"]).write_bytes(b"changed")
    elif kind == "indices": data["selected_frame_indices"] = [0, 0]
    else: Path(data["preservation_report"]).write_text(json.dumps(dict(passed=False)))
    with pytest.raises(ValueError): infer.validate(data, tmp_path)


def test_silence_or_wrong_cue_does_not_pass():
    expected = [dict(expected_outcome="affirmation", expected_message="Good. Your hips are moving back as you lower.")]
    assert not score.evaluate([], expected)["passed"]
    good = dict(context=0, eligible=True, outcome="affirmation", message=expected[0]["expected_message"])
    assert score.evaluate([good], expected)["passed"]
    wrong = dict(good, outcome="adjustment", message="As you lower, move your hips back.")
    assert not score.evaluate([good, wrong], expected)["passed"]


def test_existing_cached_puregym_control_and_no_other_component_route():
    path = score.REPO / "benchmarks/private/squat-reference-expansion-v1/tests/early2/poses.jsonl"
    if not path.exists(): pytest.skip("Private cached controls intentionally outside Git")
    rows = [r for line in path.read_text().splitlines() if (r := json.loads(line))["type"] == "pose"
            and r["source_id"] == "l83R5PblSMA"]
    rules = json.loads((score.REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    context = dict(component="hips", bout_id="fixed", setup_frame_index=3,
                   frame_indices=[5, 6, 7, 8], sequence_frame_indices=list(range(20)), facing="image_right")
    predictions, trace = score.predict(rows, [context], rules)
    assert len(predictions) == 4 and all(r["outcome"] == "affirmation" for r in predictions)
    assert all(r["selected_side"] is None for r in trace[:3])
    assert all(r["selected_side"] == "right" for r in trace[3:])
    with pytest.raises(ValueError, match="Hip-only"):
        score.predict(rows, [dict(context, component="feet")], rules)
