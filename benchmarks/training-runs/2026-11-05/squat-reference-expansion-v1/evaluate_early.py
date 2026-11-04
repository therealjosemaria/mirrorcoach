"""Apply incumbent rules to frozen eligible windows, then score expected meaning."""
import json
import math
from pathlib import Path

from mirrorcoach.foot_practice import assess as foot_assess, REQUIRED
from mirrorcoach.hip_back_guidance import measure as hip_measure
from mirrorcoach.hip_practice import assess as hip_assess


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]


def visible_feet(points):
    return points is not None and len(points) == 33 and all(
        len(points[i]) == 4 and all(math.isfinite(v) for v in points[i])
        and points[i][3] >= .6 and 0 <= points[i][0] <= 1 and 0 <= points[i][1] <= 1
        for i in REQUIRED)


def predictions(rows, contexts, rules):
    """Only context/eligibility is consumed here; expected answers are not inputs."""
    output = []
    for context in contexts:
        source_rows = [r for r in rows if r["source_id"] == context["source_id"]]
        if context["component"] == "hips":
            first = min(source_rows, key=lambda r: abs(r["source_seconds"] - context["anchor_seconds"]))
            if abs(first["source_seconds"] - context["anchor_seconds"]) > .02:
                raise ValueError("Frozen hip anchor absent")
            anchor = hip_measure(first["image_points"], first["size"], rules)
            selected = [r for r in source_rows if any(abs(r["source_seconds"] - t) < .02
                        for t in context["endpoint_seconds"])]
        else:
            selected = [r for r in source_rows if context["start"] <= r["source_seconds"] <= context["end"]]
        for row in selected:
            result = dict(source_id=row["source_id"], component=context["component"],
                          source_seconds=row["source_seconds"], eligible=False,
                          outcome=None, message=None)
            try:
                if context["component"] == "hips":
                    current = hip_measure(row["image_points"], row["size"], rules)
                    prediction = hip_assess(anchor, current, exercise="bodyweight_squat",
                                            facing=context["facing"], minimum_bend=10)
                else:
                    if not visible_feet(row["image_points"]):
                        raise ValueError("Required image foot/body landmarks not visible")
                    prediction = foot_assess(row["world_points"], exercise="bodyweight_squat",
                                             minimum_visibility=.6)
                result.update(eligible=True, outcome=prediction["outcome"],
                              message=prediction["message"], evidence=prediction["evidence"])
            except ValueError as error:
                result["reason"] = str(error)
            output.append(result)
    return output


def verdict(rows, expected):
    cases = []
    for expectation in expected:
        observations = [r for r in rows if r["source_id"] == expectation["source_id"]
                        and r["component"] == expectation["component"]]
        eligible = [r for r in observations if r["eligible"]]
        supported = [r for r in eligible if r["outcome"] == expectation["outcome"]
                     and r["message"] == expectation["message"]]
        wrong = [r for r in eligible if r not in supported]
        cases.append(dict(source_id=expectation["source_id"], component=expectation["component"],
                          expected_observations=len(observations), usable=len(eligible),
                          supported=len(supported), unsupported=len(wrong),
                          uncovered=len(observations)-len(eligible),
                          passed=bool(supported) and not wrong,
                          first_proposed_cue=eligible[0] if eligible else None))
    return dict(passed=bool(cases) and all(r["passed"] for r in cases), cases=cases,
                note="Raw eligibility-scored predictions, not delivered speech or clinical accuracy.")


def run():
    labels = json.loads((ROOT / "references/EARLY_TEST_REVIEW.json").read_text())
    contexts, expected = [], []
    for case in labels["cases"]:
        for component, spec in case["components"].items():
            if component == "hips" and spec.get("admitted"):
                contexts.append(dict(source_id=case["source_id"], component=component,
                                     anchor_seconds=spec["first_observation_source_seconds"],
                                     endpoint_seconds=spec["lowering_endpoint_candidates"], facing=spec["facing"]))
            elif component == "feet" and spec.get("admitted_for_direction_claim"):
                contexts.append(dict(source_id=case["source_id"], component=component,
                                     start=spec["source_window"][0], end=spec["source_window"][1]))
            else:
                continue
            expected.append(dict(source_id=case["source_id"], component=component,
                                 outcome=spec["expected_outcome"], message=spec["expected_message"]))
    private = REPO / "benchmarks/private/squat-reference-expansion-v1/tests/early2/poses.jsonl"
    rows = [r for line in private.read_text().splitlines() if (r := json.loads(line))["type"] == "pose"]
    rules = json.loads((ROOT.parent.parent / "2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    actual = predictions(rows, contexts, rules)
    return dict(**verdict(actual, expected), predictions=actual, new_model_calls=0,
                remaining_six_run=False, training_updates=0,
                unsupported_stance_torso_bands_transferred=False)


if __name__ == "__main__":
    result = run()
    with (ROOT / "EARLY_RESULTS.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k != "predictions"}))
