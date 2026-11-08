"""Retain the latest fitted-bank positives from cached features; no perception."""
import hashlib
import json
from pathlib import Path

from mirrorcoach.reference_posture import ReferencePostureModel
from mirrorcoach.torso_response import assess_regions


def main():
    here = Path(__file__).resolve().parent
    repo = here.parents[4]
    decisions_path = repo / "benchmarks/training-runs/2026-11-06/reference-context-replay-v2/DECISIONS.json"
    decisions = json.loads(decisions_path.read_text())
    bank = repo / "benchmarks/private/reference-posture-run-v1/candidate/model.json"
    bank_sha = decisions["model_sha256"]
    assert bank_sha.startswith("6950ba79")
    model = ReferencePostureModel.load(bank, expected_sha256=bank_sha)
    split = json.loads((repo / "benchmarks/training-runs/2026-11-03/family-split-v4.json").read_text())
    family = next(r["source_family_id"] for r in split["roles"] if r["source_id"] == "t_QsjDtqHN4")
    rows = []
    for row in decisions["trace"]:
        old = row["prediction"].get("posture")
        if not old or old.get("outcome") != "affirmation":
            continue
        m = row["measurement"]
        query = dict(context="unloaded-bodyweight-nearside-bottom-v1", family=family,
                     features=m["features"], torso_degrees=m["torso_degrees"],
                     sensitivity_degrees=m["sensitivity_degrees"])
        prediction = model.assess_bottom(query)
        assert prediction == old
        reference = dict(id=bank_sha, exercise="bodyweight_squat",
                         view_context="healthfx_fixed_nearside_image_left",
                         position_context="known_squat_compatible_reference_context",
                         accepted_intervals=prediction["accepted_intervals"])
        response = assess_regions(m["torso_degrees"], reference,
                                  evidence_id="retained-healthfx-" + str(row["timestamp"]),
                                  view_context=reference["view_context"],
                                  position_context=reference["position_context"])
        assert response["relation"] == "inside"
        rows.append(dict(source_pts_seconds=row["timestamp"], response=response,
                         bank_prediction=prediction))
    assert len(rows) == 21
    explicit = [r for r in rows if r["source_pts_seconds"] in (67.4, 67.6)]
    assert len(explicit) == 2
    output = dict(status="all_21_retained_fitted_bank_positives_preserved",
                  bank_sha256=bank_sha, own_source_family_excluded=family,
                  new_pose_calls=0, refits=0, neural_training=0,
                  scope="Known squat context; no new exact-position veto. Unchanged bank replay, not new independent validation.",
                  retained_cue_evidence=explicit, all_retained_positive_rows=rows,
                  inputs_sha256={str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in (bank, decisions_path)},
                  caution="Regions depend on current compatible neighbours; reference change alone is not physical progress. Old narrow-band departures are historical diagnostics only.")
    (here / "RETAINED_CONTEXT_REPLAY.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(dict(retained_positive_rows=len(rows), cue_evidence_rows=len(explicit),
                         new_pose_calls=0, refits=0)))


if __name__ == "__main__":
    main()
