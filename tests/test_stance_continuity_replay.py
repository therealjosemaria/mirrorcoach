from scripts.run_stance_continuity import replay


def test_real_source_state_replay_preserves_cues_and_pivot_reset():
    result = replay()
    assert result["passed"] and len(result["flag_checks"]) == 8
    assert sum(c["stage"] == "after_confirmed54.4" for c in result["flag_checks"]) == 4
    assert sum(c["stage"] == "reacquiring_before54.4" for c in result["flag_checks"]) == 3
    assert result["events"][0]["outcome"] == "adjustment"
    assert result["events"][1]["outcome"] == "affirmation"
    assert not result["automatic_change_detection"]
    assert not result["reduction_in_delivered_false_speech_demonstrated"]


def test_real_source_raw_flags_remain_distinct_from_retained_state():
    rows = replay()["rows"]
    row = next(r for r in rows if r["source_seconds"] == 58.6)
    assert row["raw_stance"]["outcome"] == "adjustment"
    assert row["last_confirmed_relationship"] == "matches" and row["assessment_current"]
    assert row["feedback"] is None
