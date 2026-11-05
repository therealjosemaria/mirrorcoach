"""Replay one exposed frozen lowering sequence using cached landmarks only."""
import datetime
import hashlib
import json
from pathlib import Path

from hip_start import HipStartGuidance
from mirrorcoach.locked_hip_leg import LockedHipLeg

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run():
    card = json.loads((HERE / "CONTRACT.json").read_text())
    started = datetime.datetime.fromisoformat(card["started_at_utc"])
    elapsed = (datetime.datetime.now(datetime.timezone.utc) - started).total_seconds()
    if not 0 <= elapsed < 1800:
        raise ValueError("Fresh repair window expired; no replay")
    for path, digest in card["protected"].items():
        if sha(REPO / path) != digest:
            raise ValueError("Protected input changed: " + path)
    old = HERE.parent / "hip-five-transfer-v1"
    baseline = json.loads((old / "BEFORE.json").read_text())
    for path, digest in baseline["protected"].items():
        if sha(REPO / path) != digest:
            raise ValueError("Prior capability file changed: " + path)
    plan = json.loads((old / "PLAN-B1-PSPaVhFs.json").read_text())
    ledger = REPO / "benchmarks/private/hip-five-transfer-v1/inference/B1-PSPaVhFs-poses.jsonl"
    audit = json.loads((old / "evaluation/POST_RESULT_AUDIT.json").read_text())
    if sha(ledger) != audit["cached_ledger_sha256"]:
        raise ValueError("Cached pose ledger changed")
    rows = {r["frame"]: r for line in ledger.read_text().splitlines()
            if (r := json.loads(line))["type"] == "pose"}
    context = plan["contexts"][0]
    setup = rows[context["setup_frame_index"]]
    rules = json.loads((REPO / "benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json").read_text())["hip_measure_rules"]
    leg = LockedHipLeg(setup["image_points"], setup["size"], rules)
    policy = HipStartGuidance(leg.setup_measurement, facing=context["facing"])
    trace = []
    for frame in context["frame_indices"]:
        row = rows[frame]
        measurement = leg.measure(row["image_points"], row["size"])
        output = policy.update(measurement)
        trace.append(dict(source_seconds=row["source_seconds"], output=output,
                          retained_start_observation=policy.observation))
    passed = (trace[0]["output"]["outcome"] == "affirmation"
              and all(t["output"] is None for t in trace[1:]))
    return dict(task="hip-start-repair-v1", passed=passed, trace=trace,
                new_pose_calls=0, training_updates=0, new_sources=0,
                selected_side=leg.side, old_failure_unchanged=True,
                old_file_hashes_preserved=len(baseline["protected"]),
                protected_run_files_preserved=len(card["protected"]),
                elapsed_seconds_at_replay=elapsed,
                limits="One exposed initiation opportunity, not old-task4/4, not fresh transfer or validated correction accuracy.")


if __name__ == "__main__":
    result = run()
    with (HERE / "REPLAY.json").open("x") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
