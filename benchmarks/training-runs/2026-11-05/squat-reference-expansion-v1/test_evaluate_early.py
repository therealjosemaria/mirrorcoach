import importlib.util
from pathlib import Path


spec = importlib.util.spec_from_file_location("early_score", Path(__file__).with_name("evaluate_early.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def expected():
    return [dict(source_id="a", component="feet", outcome="affirmation", message="Good. Keep your toes slightly turned outward.")]


def test_no_predictions_or_only_unavailable_does_not_pass():
    assert not module.verdict([], expected())["passed"]
    row = dict(source_id="a", component="feet", eligible=False)
    value = module.verdict([row], expected())
    assert not value["passed"] and value["cases"][0]["uncovered"] == 1


def test_one_good_output_cannot_hide_a_swapped_or_wrong_correction():
    good = dict(**expected()[0], eligible=True)
    bad = dict(good, outcome="adjustment", message="Turn your toes slightly outward.")
    assert module.verdict([good], expected())["passed"]
    value = module.verdict([good, bad], expected())
    assert not value["passed"] and value["cases"][0]["unsupported"] == 1


def test_correct_outcome_with_inaccurate_words_is_not_supported():
    row = dict(**expected()[0], eligible=True)
    row["message"] = "Your feet are straight."
    assert not module.verdict([row], expected())["passed"]


def test_image_visibility_guard_rejects_missing_or_out_of_frame_feet():
    assert not module.visible_feet(None)
    points = [[.5, .5, 0, 1] for _ in range(33)]
    assert module.visible_feet(points)
    points[31][0] = -1
    assert not module.visible_feet(points)
