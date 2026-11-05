"""Frozen hip-only source scoring with a setup-selected leg; no foot policy."""
import hashlib
import json
from pathlib import Path

from mirrorcoach.hip_practice import assess
from mirrorcoach.locked_hip_leg import LockedHipLeg

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]


def predict(rows, contexts, rules):
    by_index = {r["frame"]: r for r in rows}
    predictions, trace, locks = [], [], {}
    for number, context in enumerate(contexts):
        if context["component"] != "hips":
            raise ValueError("Hip-only task; other components deferred/protected")
        setup_index, bout = context["setup_frame_index"], context["bout_id"]
        if bout in locks:
            old_setup, leg, error = locks[bout]
            if old_setup != setup_index:
                raise ValueError("One fixed setup per continuous bout required")
        else:
            setup = by_index[setup_index]
            leg, error = None, None
            try:
                leg = LockedHipLeg(setup["image_points"], setup["size"], rules)
            except ValueError as exc:
                error = str(exc)
            locks[bout] = (setup_index, leg, error)
            for index in context["sequence_frame_indices"]:
                row = by_index[index]
                if index < setup_index:
                    trace.append(dict(bout_id=bout, frame=index, selected_side=None, measurement=None))
                else:
                    trace.append(dict(bout_id=bout, frame=index, selected_side=leg.side if leg else None,
                                      measurement=leg.measure(row["image_points"], row["size"]) if leg else None))
        for index in context["frame_indices"]:
            row = by_index[index]
            result = dict(context=number, frame=index, source_seconds=row["source_seconds"],
                          eligible=False, outcome=None, message=None, selected_side=leg.side if leg else None)
            try:
                if error:
                    raise ValueError(error)
                value = assess(leg.setup_measurement, leg.measure(row["image_points"], row["size"]),
                               exercise="bodyweight_squat", facing=context["facing"], minimum_bend=10)
                result.update(eligible=True, outcome=value["outcome"], message=value["message"], evidence=value["evidence"])
            except ValueError as exc:
                result["reason"] = str(exc)
            predictions.append(result)
    return predictions, trace


def evaluate(predictions, expected):
    checks = []
    for number, context in enumerate(expected):
        rows = [r for r in predictions if r["context"] == number]
        usable = [r for r in rows if r["eligible"]]
        supported = [r for r in usable if r["outcome"] == context["expected_outcome"] and r["message"] == context["expected_message"]]
        wrong = [r for r in usable if r not in supported]
        checks.append(dict(context=number, samples=len(rows), usable=len(usable), supported=len(supported),
                           unsupported=len(wrong), unavailable=len(rows)-len(usable), passed=bool(supported) and not wrong))
    return dict(passed=bool(checks) and all(c["passed"] for c in checks), contexts=checks)


def run(plan_path, ledger):
    plan = json.loads(Path(plan_path).read_text())
    for path, expected in plan["locked_files"].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen input changed before scoring")
    rows = [r for line in Path(ledger).read_text().splitlines() if (r := json.loads(line))["type"] == "pose"]
    assert {r["source_id"] for r in rows} == {plan["source_id"]}
    assert sorted(r["frame"] for r in rows) == plan["selected_frame_indices"]
    rules = json.loads((REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    predictions, trace = predict(rows, plan["contexts"], rules)
    expected = json.loads(Path(plan["expected_file"]).read_text())["contexts"]
    value = evaluate(predictions, expected)
    first = next((r for r in predictions if r["eligible"]), None)
    return dict(**value, source_id=plan["source_id"], status="pass" if value["passed"] else "fail",
                predictions=predictions, locked_sequence=trace, proposed_cues=[first] if first else [],
                actual_speech_delivered=False, foot_direction_evaluated=False, new_scoring_pose_calls=0,
                training_updates=0)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", required=True)
    p.add_argument("--ledger", required=True)
    args = p.parse_args()
    value = run(args.plan, args.ledger)
    with (ROOT / ("SCORE-" + value["source_id"] + ".json")).open("x") as f:
        json.dump(value, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in value.items() if k not in ("predictions", "locked_sequence")}))
