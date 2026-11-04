from pathlib import Path
import pytest

from scripts.run_visible_leg_lock import REPO, RUN, replay


pytestmark = pytest.mark.skipif(
    not (RUN / "INPUT_LOCK.json").exists() or not (
        REPO / "benchmarks/private/squat-reference-expansion-v1/tests/early2/poses.jsonl"
    ).exists(), reason="Private cached replay inputs are intentionally not in Git")


def test_cached_leg_is_selected_at_setup_without_retrospective_preselection():
    result = replay()
    assert result["passed"] and result["post_setup_samples"] == 17
    assert result["pre_setup_samples"] == 3
    assert all(r["selected_side"] is None for r in result["sequence"][:3])
    assert all(r["selected_side"] == "right" for r in result["sequence"][3:])
    assert all(r["indices"] == [24, 26, 28, 30, 32] for r in result["sequence"][3:])


def test_four_measurements_yield_one_proposed_affirmation_and_preserve_failure():
    result = replay()
    assert len(result["checks"]) == 4 and all(r["passed"] for r in result["checks"])
    assert len(result["proposed_cues"]) == 1
    assert result["proposed_cues"][0]["message"] == "Good. Your hips are moving back as you lower."
    assert result["original_failed_result_preserved"]
    assert result["new_pose_calls"] == result["training_updates"] == 0
