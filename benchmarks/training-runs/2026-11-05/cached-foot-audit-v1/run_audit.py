"""Test one frozen image descriptor on existing exposed pose records only."""
import hashlib
import json
from pathlib import Path

from projected_fan import measure

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]


def samples():
    source = REPO / "benchmarks/private/squat-six-transfer-v1/inference/xqvCmoLULNY-poses.jsonl"
    xhit = [r for line in source.read_text().splitlines() if (r := json.loads(line))["type"] == "pose"]
    old = json.loads((REPO / "benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/EARLY_RESULTS.json").read_text())
    times = {r["source_seconds"] for r in old["predictions"] if r["component"] == "feet" and r["eligible"]}
    source = REPO / "benchmarks/private/squat-reference-expansion-v1/tests/early2/poses.jsonl"
    fittr = [r for line in source.read_text().splitlines() if (r := json.loads(line))["type"] == "pose"
             and r["source_id"] == "Ul2idJKmpAc" and r["source_seconds"] in times]
    assert len(xhit) == 22 and {r["source_id"] for r in xhit} == {"xqvCmoLULNY"}
    assert len(fittr) == 17
    return xhit + fittr


def run():
    lock = json.loads((ROOT / "INPUT_LOCK.json").read_text())
    for path, expected in lock["sha256"].items():
        if hashlib.sha256((REPO / path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen audit input changed: " + path)
    rows = [dict(source_id=row["source_id"], frame=row["frame"], source_seconds=row["source_seconds"],
                 measurement=measure(row["image_points"], row["size"])) for row in samples()]
    summaries = []
    for source in ("xqvCmoLULNY", "Ul2idJKmpAc"):
        values = [r["measurement"] for r in rows if r["source_id"] == source]
        observable = [r for r in values if r["observable"]]
        summaries.append(dict(source_id=source, samples=len(values), observable=len(observable),
                              nominal_fan=sum(r["projected_gap_pixels"] > 0 for r in observable),
                              corner_stable_fan=sum(r["relation"] == "corner_stable_projected_fan" for r in observable),
                              corner_sensitive=sum(r["relation"] == "corner_sensitive" for r in observable),
                              corner_stable_convergence=sum(r["relation"] == "corner_stable_projected_convergence" for r in observable),
                              min_gap_pixels=min((r["projected_gap_pixels"] for r in observable), default=None),
                              max_gap_pixels=max((r["projected_gap_pixels"] for r in observable), default=None)))
    criterion = all(s["corner_stable_fan"] == s["samples"] for s in summaries)
    return dict(descriptor_limited_criterion_passed=criterion, coaching_rule_promoted=False,
                summaries=summaries, rows=rows, new_model_calls=0, training_updates=0,
                scope="One projected descriptor on39exposed positive frames. Even a pass is not outward-yaw, correct-form or correction validation; a known parallel-feet perspective counterexample exists.")


if __name__ == "__main__":
    value = run()
    with (ROOT / "CANDIDATE_RESULTS.json").open("x") as f:
        json.dump(value, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in value.items() if k != "rows"}))
