"""Replay cached stance observations with separately reviewed change evidence."""
import hashlib
import json
from pathlib import Path

from mirrorcoach.stance_continuity import StanceContinuity


REPO = Path(__file__).resolve().parents[1]
RUN = REPO / "benchmarks/training-runs/2026-11-05/stance-continuity-v1"
PARENT = REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2"


def replay():
    labels = json.loads((RUN / "evaluation/SOURCE_LABELS.json").read_text())
    for path, expected in labels["frozen_parent_sha256"].items():
        if hashlib.sha256((REPO / path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen parent changed: " + path)
    samples = json.loads((PARENT / "MEASUREMENTS.json").read_text())["samples"]
    front = sorted((r for r in samples if r["view"] == "front" and r["dense_rate_sample"]),
                   key=lambda r: r["source_pts_seconds"])
    by_time = {round(r["source_pts_seconds"], 3): r for r in front}
    assert all(by_time[t]["stance"]["match"] for t in (54., 54.2, 54.4))
    assert by_time[49.]["stance"]["outcome"] == "adjustment"
    state = StanceContinuity()
    rows, events = [], []
    for row in front:
        time = row["source_pts_seconds"]
        kwargs = {}
        if abs(time - 49.) < 1e-6:
            kwargs = dict(event="confirm", relationship="narrower", clear_evidence=True,
                          evidence_id="independent-narrow-setup-and-frozen49s-comparison")
        elif abs(time - 50.2) < 1e-6:
            kwargs = dict(event="reposition", clear_evidence=True,
                          evidence_id="reviewed-first-changed-shoe-sample50.2")
        elif abs(time - 54.4) < 1e-6:
            kwargs = dict(event="confirm", relationship="matches", clear_evidence=True,
                          evidence_id="reviewed-stable-feet-and-frozen54.0-54.2-54.4-matches")
        elif abs(time - 62.8) < 1e-6:
            kwargs = dict(event="context_reset", clear_evidence=True,
                          evidence_id="independently-reviewed-shoe-pivot62.8")
        result = state.update(time, **kwargs)
        record = dict(source_seconds=time, raw_stance=row["stance"], **result)
        rows.append(record)
        if result["feedback"]:
            events.append(dict(source_seconds=time, **result["feedback"]))
    actual = {round(r["source_seconds"], 3): r for r in rows}
    checks = []
    for case in labels["flag_cases"]:
        result = actual[case["source_seconds"]]
        assert result["feedback"] is None
        if case["stage"] == "after_confirmed54.4":
            assert result["assessment_current"]
            assert result["last_confirmed_relationship"] == "matches"
        else:
            assert not result["assessment_current"]
        checks.append(dict(source_seconds=case["source_seconds"], stage=case["stage"], passed=True))
    assert [r["source_seconds"] for r in events] == [49., 54.4]
    assert [r["message"] for r in events] == [
        "Move your feet a little farther apart.", "Good. Keep your feet at that width."]
    return dict(passed=True, events=events, flag_checks=checks, rows=rows,
                new_pose_calls=0, training_updates=0,
                automatic_change_detection=False,
                reduction_in_delivered_false_speech_demonstrated=False,
                raw_parent_rates_rescored=False,
                evidence_labels_sha256=hashlib.sha256((RUN / "evaluation/SOURCE_LABELS.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    result = replay()
    with (RUN / "REPLAY.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}))
