"""Audit documented inputs for the specified metric route; never judge form."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
GROUPS = ("person_and_axis_identity", "matched_camera_geometry", "validated_metric_plane",
          "endpoints_on_plane", "independent_body_frame", "validated_error_bound", "continuity_context")
SOURCES = ("xqvCmoLULNY", "Ul2idJKmpAc")


def audit(evidence, rows):
    groups = evidence["condition_assessments"]
    if len(groups) != len(GROUPS) or {g["group"] for g in groups} != set(GROUPS):
        raise ValueError("All seven distinct frozen condition groups required")
    if any(g["status"] not in ("documented", "partial", "missing") for g in groups):
        raise ValueError("Unknown documentation status")
    identities = [(r["source_id"], r["packet_frame_index"]) for r in rows]
    if len(set(identities)) != len(rows) or any(source not in SOURCES for source, _ in identities):
        raise ValueError("Only unique cached XHIT/FITTR row identities required")
    blockers = [g["group"] for g in groups if g["status"] != "documented"]
    summaries = [dict(source_id=source, cached_rows=sum(r["source_id"] == source for r in rows),
                      documented_metric_input_rows=0 if blockers else sum(r["source_id"] == source for r in rows))
                 for source in SOURCES]
    return dict(condition_statuses={g["group"]: g["status"] for g in groups},
                blockers=blockers, sources=summaries,
                cached_rows=len(rows), documented_metric_input_rows=sum(s["documented_metric_input_rows"] for s in summaries),
                source_form_assessed=False, new_spoken_response=None, coaching_promoted=False,
                scope="Documented evidence completeness for one metric route. Documentation is not automatic calibration verification. This gate neither proves nor rules out separately validated qualitative coaching.")


def run():
    lock = json.loads((ROOT / "INPUT_LOCK.json").read_text())
    for path, expected in lock["sha256"].items():
        if hashlib.sha256((REPO / path).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen condition input changed: " + path)
    evidence = json.loads((ROOT / "view_review/DOCUMENTED_EVIDENCE.json").read_text())
    rows = json.loads((ROOT / "view_review/CACHED_ROWS.json").read_text())["rows"]
    assert len(rows) == 39
    return dict(**audit(evidence, rows), new_pose_calls=0, training_updates=0)


if __name__ == "__main__":
    result = run()
    with (ROOT / "CACHED_VIEW_RESULTS.json").open("x") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))
