import copy
import json
import sqlite3
import pytest
from mirrorcoach.engine import CurlSession
from mirrorcoach.fixtures import curls
from mirrorcoach.pose import Pose
from mirrorcoach.storage import save_summary


def feed(frames, target=10):
    session = CurlSession(target)
    results = [session.process(Pose.parse(f)) for f in frames]
    return session, results


@pytest.mark.parametrize("mirrored", [False, True])
def test_ten_full_curls_count_once_and_stop(mirrored):
    session, results = feed(curls(12, mirrored=mirrored))
    assert session.reps == 10
    assert sum(bool(r["cue"] and "Set complete" in r["cue"]) for r in results) == 1
    assert sum(bool(r["cue"]) for r in results) == 10


def test_geometry_is_invariant_to_reflection():
    _, a = feed(curls(1))
    _, b = feed(curls(1, mirrored=True))
    for x, y in zip(a, b):
        assert x["elbow_degrees"] == pytest.approx(y["elbow_degrees"])
        assert x["reps"] == y["reps"]


def test_occlusion_aborts_cycle_and_next_complete_cycle_counts():
    frames = list(curls(2))
    for f in frames[35:40]:
        f["points"]["wrist"]["confidence"] = 0.1
    session, results = feed(frames)
    assert session.reps == 1
    assert any(r["status"] == "tracking_lost" for r in results)


@pytest.mark.parametrize("change", ["gap", "person"])
def test_no_rep_spans_capture_gap_or_person_change(change):
    frames = list(curls(1))
    for f in frames[36:]:
        if change == "gap":
            f["timestamp"] += 2
        else:
            f["person_id"] = "bystander"
    session, _ = feed(frames)
    assert session.reps == 0


def test_partial_curls_and_static_jitter_do_not_count():
    frames = list(curls(2))
    # Only frames in the extended zone, with small wrist jitter.
    frames = [f for i, f in enumerate(frames) if i % 78 < 10]
    for i, f in enumerate(frames):
        f["timestamp"] = i * 0.05
        f["points"]["wrist"]["x"] += (i % 3)-1
    assert feed(frames)[0].reps == 0


def test_corrections_require_persistence_and_have_cooldown():
    frames = list(curls(3, swing=True))
    _, results = feed(frames)
    times = [f["timestamp"] for f, r in zip(frames, results) if r["cue"] and "upper arm" in r["cue"]]
    assert times and times[0] >= 0.35
    assert all(b-a >= 6-1e-6 for a, b in zip(times, times[1:]))
    _, clean = feed(curls(1))
    assert not any(r["observations"] for r in clean)


def test_duplicate_timestamp_does_not_mutate_session():
    frame = next(curls(1))
    session = CurlSession()
    session.process(Pose.parse(frame))
    with pytest.raises(ValueError, match="strictly increase"):
        session.process(Pose.parse(frame))
    assert session.reps == 0


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, "0.5", None])
def test_reject_bad_landmarks(value):
    frame = next(curls(1))
    frame["points"]["wrist"]["x"] = value
    with pytest.raises(ValueError):
        Pose.parse(frame)


def test_degenerate_geometry_does_not_count():
    frames = list(curls(1))
    for f in frames:
        f["points"]["wrist"] = copy.copy(f["points"]["elbow"])
    session, results = feed(frames)
    assert session.reps == 0
    assert all(r["status"] == "tracking_lost" for r in results)


def test_local_summary_is_idempotent_and_contains_no_landmarks(tmp_path):
    path = tmp_path / "sets.sqlite3"
    summary = {"exercise": "dumbbell_curl", "reps": 10}
    save_summary(path, "test", summary)
    save_summary(path, "test", summary)
    with sqlite3.connect(path) as db:
        rows = db.execute("SELECT summary FROM sets").fetchall()
    assert len(rows) == 1
    assert json.loads(rows[0][0]) == summary


def test_count_only_ignores_untrusted_hip_without_emitting_corrections():
    frames = list(curls(5, swing=True))
    for frame in frames:
        frame["points"]["hip"] = {"x": 0, "y": 0, "confidence": 0}
    session = CurlSession(5, counts_only=True)
    results = [session.process(Pose.parse(frame)) for frame in frames]
    assert session.reps == 5 and session.done
    assert sum(bool(r["cue"]) for r in results) == 5
    assert not any(r["observations"] or "upper arm" in (r["cue"] or "") for r in results)
    # The existing correction-enabled mode still requires a trusted hip.
    assert feed(frames, target=5)[0].reps == 0


@pytest.mark.parametrize("joint", ["shoulder", "elbow", "wrist"])
def test_count_only_still_rejects_untrusted_arm(joint):
    session = CurlSession(5, counts_only=True)
    for frame in curls(5):
        frame["points"][joint]["confidence"] = 0.59
        assert session.process(Pose.parse(frame))["status"] == "tracking_lost"
    assert session.reps == 0
