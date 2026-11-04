"""Cached-only replay of one setup-selected leg through the PureGym squat."""
import hashlib
import json
from pathlib import Path

from mirrorcoach.hip_practice import assess
from mirrorcoach.locked_hip_leg import LockedHipLeg, RIGHT


REPO = Path(__file__).resolve().parents[1]
RUN = REPO / "benchmarks/training-runs/2026-11-05/visible-leg-lock-v1"


def replay():
    lock = json.loads((RUN / "INPUT_LOCK.json").read_text())
    for relative, expected in lock["sha256"].items():
        if hashlib.sha256((REPO / relative).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen replay input changed: " + relative)
    contract = json.loads((RUN / "CONTRACT.json").read_text())
    private = REPO / lock["pose_ledger"]
    rows = [r for line in private.read_text().splitlines()
            if (r := json.loads(line))["type"] == "pose"
            and r["source_id"] == contract["selection"]["source_id"]]
    rows.sort(key=lambda r: r["source_seconds"])
    assert len(rows) == 20
    assert all(a["source_seconds"] < b["source_seconds"] for a, b in zip(rows, rows[1:]))
    setup_time = contract["selection"]["setup_source_seconds"]
    setup = next(r for r in rows if r["source_seconds"] == setup_time)
    rules = json.loads((REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    selected = LockedHipLeg(setup["image_points"], setup["size"], rules)
    assert selected.side == "right" and selected.indices == RIGHT
    sequence, measured = [], {}
    for row in rows:
        time = row["source_seconds"]
        if time < setup_time:
            sequence.append(dict(source_seconds=time, state="pre_setup", selected_side=None,
                                 measurement=None))
            continue
        current = selected.measure(row["image_points"], row["size"])
        measured[time] = current
        sequence.append(dict(source_seconds=time, state="locked", selected_side=selected.side,
                             indices=list(selected.indices), measurement=current))
        assert selected.side == "right" and selected.indices == RIGHT
        assert current["observable"]
    first = selected.setup_measurement
    predictions = []
    # Predictions consume only measurements/context, not expected answers.
    for time in contract["endpoint_source_seconds"]:
        prediction = assess(first, measured[time], exercise="bodyweight_squat",
                            facing=contract["facing"], minimum_bend=contract["unchanged_rules"]["minimum_bend"])
        predictions.append(dict(source_seconds=time, **prediction))
    expected = json.loads((RUN / "evaluation/EXPECTATIONS.json").read_text())["cases"]
    assert len(predictions) == len(expected) == 4
    checks = [dict(source_seconds=p["source_seconds"], passed=(
        p["source_seconds"] == e["endpoint_source_seconds"] and
        p["outcome"] == e["expected_outcome"] and p["message"] == e["expected_message"]))
        for p, e in zip(predictions, expected)]
    old = json.loads((REPO / "benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/EARLY_RESULTS.json").read_text())
    old_case = next(c for c in old["cases"] if c["source_id"] == "l83R5PblSMA")
    assert old_case["usable"] == 0 and not old_case["passed"]
    return dict(passed=all(c["passed"] for c in checks), selected_side=selected.side,
                selected_indices=list(selected.indices), setup_source_seconds=setup_time,
                post_setup_samples=len(measured), pre_setup_samples=len(rows)-len(measured),
                sequence=sequence, predictions=predictions, checks=checks,
                proposed_cues=[dict(message=predictions[0]["message"], outcome=predictions[0]["outcome"],
                                   evidence_source_seconds=predictions[0]["source_seconds"])],
                new_pose_calls=0, training_updates=0, original_failed_result_preserved=True,
                actual_speech_delivered=False,
                scope="One exposed cached source with supplied squat/view/phase context; no new-source or correction accuracy claim.")


if __name__ == "__main__":
    result = replay()
    with (RUN / "REPLAY.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k not in ("sequence", "predictions")}))
