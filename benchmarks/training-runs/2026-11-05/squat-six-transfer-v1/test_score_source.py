import importlib.util
import json
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location("six_score", Path(__file__).with_name("score_source.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


EXPECTED = [dict(component="feet", expected_outcome="affirmation", expected_message="Good feet")]


def test_silence_does_not_pass_an_applicable_coaching_opportunity():
    assert not module.evaluate([], EXPECTED)["passed"]
    value = module.evaluate([dict(context=0, eligible=False)], EXPECTED)
    assert not value["passed"] and value["contexts"][0]["unavailable"] == 1


def test_supported_cue_with_explicit_measurement_gaps_is_not_all_frame_success():
    good = dict(context=0, eligible=True, component="feet", outcome="affirmation", message="Good feet")
    value = module.evaluate([good, dict(context=0, eligible=False)], EXPECTED)
    assert value["passed"] and value["contexts"][0]["supported"] == 1
    assert value["contexts"][0]["unavailable"] == 1


def test_one_unsupported_prediction_cannot_hide_behind_correct_cue_or_queue():
    good = dict(context=0, eligible=True, component="feet", outcome="affirmation", message="Good feet")
    bad = dict(good, outcome="adjustment", message="Turn outward")
    value = module.evaluate([good, bad], EXPECTED)
    assert not value["passed"] and value["contexts"][0]["unsupported"] == 1


def test_each_separate_context_needs_its_own_supported_evidence():
    good = dict(context=0, eligible=True, component="feet", outcome="affirmation", message="Good feet")
    assert not module.evaluate([good], EXPECTED + EXPECTED)["passed"]


def cached_hip_inputs():
    path = module.REPO / "benchmarks/private/squat-reference-expansion-v1/tests/early2/poses.jsonl"
    if not path.exists():
        pytest.skip("Private cached controls are intentionally outside Git")
    rows = [r for line in path.read_text().splitlines() if (r := json.loads(line))["type"] == "pose"
            and r["source_id"] == "l83R5PblSMA"]
    rules = json.loads((module.REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    context = dict(component="hips", bout_id="pure-gym-control", setup_frame_index=3,
                   frame_indices=[5, 6, 7, 8], facing="image_right")
    return rows, rules, context


def test_existing_locked_hip_control_is_preserved_by_source_scorer():
    rows, rules, context = cached_hip_inputs()
    actual = module.predict(rows, [context], rules)
    assert len(actual) == 4
    assert all(r["eligible"] and r["selected_side"] == "right" for r in actual)
    assert all(r["outcome"] == "affirmation" and r["message"] ==
               "Good. Your hips are moving back as you lower." for r in actual)


def test_shared_bout_cannot_reselect_from_a_different_setup():
    rows, rules, context = cached_hip_inputs()
    changed = dict(context, setup_frame_index=0)
    with pytest.raises(ValueError, match="different setup"):
        module.predict(rows, [context, changed], rules)
