import json
import sqlite3
import threading
import urllib.error
import urllib.request
import pytest
from mirrorcoach.fixtures import curls
from mirrorcoach.server import CoachServer


@pytest.fixture
def service(tmp_path):
    db = tmp_path / "sessions.sqlite3"
    server = CoachServer(("127.0.0.1", 0), db, "test-pairing-token")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server, db
    server.shutdown()
    server.server_close()
    thread.join()


def post(server, path, body, token="test-pairing-token"):
    request = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}",
        data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=3) as response:
        return json.load(response)


def test_real_http_replay_finishes_and_saves_once(service):
    server, db = service
    sid = post(server, "/sessions", {"target": 10})["session_id"]
    cues = []
    for frame in curls():
        result = post(server, f"/sessions/{sid}/frame", frame)
        if result["cue"]:
            cues.append(result["cue"])
    assert result["reps"] == 10 and result["status"] == "complete"
    assert len(cues) == 10
    assert post(server, f"/sessions/{sid}/finish", {})["completed"]
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT count(*) FROM sets").fetchone()[0] == 1
    assert not server.sessions


def test_bad_auth_and_bad_frame_are_rejected(service):
    server, _ = service
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server, "/sessions", {}, token="wrong")
    assert error.value.code == 401
    sid = post(server, "/sessions", {})["session_id"]
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server, f"/sessions/{sid}/frame", {"timestamp": 0})
    assert error.value.code == 400


def test_http_count_only_option_is_validated_and_counts_without_hip(service):
    server, _ = service
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server, "/sessions", {"counts_only": "true"})
    assert error.value.code == 400
    assert not server.sessions
    sid = post(server, "/sessions", {"target": 5, "counts_only": True})["session_id"]
    for frame in curls(5, swing=True):
        frame["points"]["hip"]["confidence"] = 0
        result = post(server, f"/sessions/{sid}/frame", frame)
        assert not result["observations"]
    assert result["reps"] == 5 and result["status"] == "complete"
    assert post(server, f"/sessions/{sid}/finish", {})["completed"]
