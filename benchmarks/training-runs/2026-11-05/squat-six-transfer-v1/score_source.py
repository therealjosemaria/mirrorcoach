"""Unchanged coaching rules on frozen contexts; expected words only score outputs."""
import hashlib
import json
import math
from pathlib import Path

from mirrorcoach.foot_practice import assess as feet_assess, REQUIRED
from mirrorcoach.hip_practice import assess as hip_assess
from mirrorcoach.locked_hip_leg import LockedHipLeg

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]


def visible(points):
    return points is not None and len(points) == 33 and all(
        len(points[i]) == 4 and all(math.isfinite(v) for v in points[i])
        and points[i][3] >= .6 and 0 <= points[i][0] <= 1 and 0 <= points[i][1] <= 1
        for i in REQUIRED)


def predict(rows, contexts, rules):
    """Contexts include actor/view/indices, never expected outcomes or wording."""
    by_index = {r["frame"]: r for r in rows}
    predictions, locks = [], {}
    for number, context in enumerate(contexts):
        component = context["component"]
        locked, error = None, None
        if component == "hips":
            bout = context["bout_id"]
            setup_index = context["setup_frame_index"]
            if bout in locks:
                old_index, locked, error = locks[bout]
                if old_index != setup_index:
                    raise ValueError("Same bout cannot select a different setup")
            else:
                setup = by_index[setup_index]
                try:
                    locked = LockedHipLeg(setup["image_points"], setup["size"], rules)
                except ValueError as exc:
                    error = str(exc)
                locks[bout] = (setup_index, locked, error)
        elif component != "feet":
            raise ValueError("No new stance/torso criterion has been admitted")
        for index in context["frame_indices"]:
            row = by_index[index]
            result = dict(context=number, component=component, frame=index,
                          source_seconds=row["source_seconds"], eligible=False,
                          outcome=None, message=None)
            try:
                if component == "feet":
                    if not visible(row["image_points"]):
                        raise ValueError("Required image foot/body points not visible")
                    value = feet_assess(row["world_points"], exercise="bodyweight_squat", minimum_visibility=.6)
                else:
                    if error:
                        raise ValueError(error)
                    current = locked.measure(row["image_points"], row["size"])
                    value = hip_assess(locked.setup_measurement, current, exercise="bodyweight_squat",
                                       facing=context["facing"], minimum_bend=10)
                    result["selected_side"] = locked.side
                result.update(eligible=True, outcome=value["outcome"], message=value["message"], evidence=value["evidence"])
            except ValueError as exc:
                result["reason"] = str(exc)
            predictions.append(result)
    return predictions


def evaluate(predictions, expectations):
    results = []
    for number, expected in enumerate(expectations):
        rows = [r for r in predictions if r["context"] == number]
        eligible = [r for r in rows if r["eligible"]]
        supported = [r for r in eligible if r["outcome"] == expected["expected_outcome"]
                     and r["message"] == expected["expected_message"]]
        wrong = [r for r in eligible if r not in supported]
        results.append(dict(context=number, component=expected["component"],
                            sampled_frames=len(rows), usable=len(eligible), supported=len(supported),
                            unsupported=len(wrong), unavailable=len(rows)-len(eligible),
                            passed=bool(supported) and not wrong,
                            first_proposed_cue=eligible[0] if eligible else None))
    return dict(passed=bool(results) and all(r["passed"] for r in results), contexts=results)


def run(plan_path, ledger):
    plan = json.loads(Path(plan_path).read_text())
    for path, expected in plan["locked_files"].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen file changed before scoring: " + path)
    rows = [r for line in Path(ledger).read_text().splitlines() if (r := json.loads(line))["type"] == "pose"]
    assert {r["source_id"] for r in rows} == {plan["source_id"]}
    assert sorted(r["frame"] for r in rows) == plan["selected_frame_indices"]
    rules = json.loads((REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    predictions = predict(rows, plan["contexts"], rules)
    expected = json.loads(Path(plan["expected_file"]).read_text())["contexts"]
    scored = evaluate(predictions, expected)
    unique = {}
    for result in scored["contexts"]:
        if result["first_proposed_cue"]:
            unique.setdefault(result["component"], result["first_proposed_cue"])
    return dict(**scored, source_id=plan["source_id"], predictions=predictions,
                proposed_cues=list(unique.values()), actual_speech_delivered=False,
                new_scoring_model_calls=0, training_updates=0,
                meaning="Each prospective component/view window is one coaching opportunity; frame coverage remains explicit. Any unsupported eligible prediction fails, even if not spoken.")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", required=True)
    p.add_argument("--ledger", required=True)
    args = p.parse_args()
    result = run(args.plan, args.ledger)
    with (ROOT / ("SCORE-" + result["source_id"] + ".json")).open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k != "predictions"}))
