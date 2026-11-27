"""Verify the web app fallbacks against the real split Pi handlers."""

import json
import secrets
from urllib.parse import urlencode
from uuid import uuid4

from mirrorcoach.pi_squat_browser import PiControl, WorkoutBrowser, elapsed
from mirrorcoach.pi_squat_service import DevelopmentServer, SquatDevelopment
from run_split_workout_smoke import Exercise, browser_request, serve


def main():
    clock = [0.0]
    tokens = {role: secrets.token_urlsafe(32) for role in ("control", "relay", "voice")}
    app = SquatDevelopment(clock=lambda: clock[0], split_voice=True)
    with serve(DevelopmentServer(0, tokens, app)) as pi, serve(WorkoutBrowser(PiControl(pi.server_port, tokens["control"]))) as browser:
        x = Exercise(pi.server_port, tokens, clock)

        def snapshot():
            code, view = browser_request(browser, path="/api/status")
            assert code == 200
            return json.loads(view)

        def submit(path, code=303, ticket=None, **fields):
            data = urlencode({"ticket": ticket or snapshot()["ticket"], **fields})
            result, page = browser_request(browser, "POST", path, data, browser.origin)
            assert result == code, (path, result, page)
            return page

        assert "Connect your glasses" in browser_request(browser)[1]
        x.call("preview", "relay")  # No voice worker, microphone, or audio output.
        submit("/squats")
        initial = snapshot()
        assert (initial["sets"], initial["reps"], initial["elapsed"]) == (4, 6, 0)
        assert not initial["audio_available"] and not initial["can_begin"]
        submit("/begin", 409, sets=4, reps=6)
        submit("/save-plan", 409, sets=12, reps=6)
        submit("/save-plan", 409, sets="1.5", reps=6)
        assert snapshot()["revision"] == initial["revision"]
        submit("/save-plan", sets=2, reps=2)
        assert snapshot()["saved"] == [2, 2] and not snapshot()["can_begin"]
        assert "wait for a clear camera view" in submit("/begin", 409, sets=2, reps=2)
        x.frames(179, 4)
        assert snapshot()["can_begin"]
        assert browser_request(browser)[1].count('type="number"') == 2
        submit("/begin", 409, ticket=initial["ticket"], sets=2, reps=2)
        submit("/begin", 409, sets=2, reps=3)
        x.call("control/begin", "voice", code=401, revision=snapshot()["revision"], sets=2, reps=2)
        submit("/begin", sets=2, reps=2)
        assert snapshot()["running"] and snapshot()["stage"] == "active"
        submit("/begin", 409, sets=2, reps=2)
        x.frames(179, 4, cue="widen_stance")
        assert snapshot()["cue"] == "Move your feet a little farther apart."
        time_before_loss = snapshot()["elapsed"]
        clock[0] += 2
        lost = snapshot()
        assert lost["running"] and lost["elapsed"] == time_before_loss + 2 and not lost["vision_ready"] and lost["cue"] is None
        x.rep()
        before_reconnect = snapshot()
        prior = x.generation
        x.generation = str(uuid4())
        x.sequence = 0
        x.call("preview", "relay")
        assert snapshot()["current_reps"] == before_reconnect["current_reps"] == 1
        assert snapshot()["running"] and not snapshot()["vision_ready"]
        x.call("preview", "relay", code=400, generation=prior)
        x.rep()
        rest = snapshot()
        assert rest["stage"] == "rest" and rest["sets_done"] == 1 and rest["running"]
        clock[0] += 4
        assert snapshot()["elapsed"] == rest["elapsed"] + 4
        submit("/next-set", 409)
        x.frames(179, 4)
        submit("/next-set")
        x.rep()
        x.rep()
        finished = snapshot()
        assert finished["stage"] == "complete" and finished["sets_done"] == 2 and not finished["running"]
        clock[0] += 12
        assert snapshot()["elapsed"] == finished["elapsed"]
        submit("/new-workout")
        assert snapshot()["elapsed"] == 0 and snapshot()["stage"] == "initialized"
        submit("/squats", 409, ticket=initial["ticket"])
        submit("/squats")
        submit("/save-plan", sets=4, reps=6)
        x.frames(179, 4)
        submit("/begin", sets=4, reps=6)
        x.rep()
        clock[0] += 11
        submit("/finish")  # A camera failure must not block finishing.
        ended = snapshot()
        assert ended["stage"] == "stopped" and ended["current_reps"] == 1 and ended["sets_done"] == 0
        clock[0] += 5
        assert snapshot()["elapsed"] == ended["elapsed"] and not snapshot()["running"]
        assert browser_request(browser, "POST", "/new-workout", urlencode({"ticket": ended["ticket"]}), "https://unrelated.invalid")[0] == 403
        browser.pi.port = 0
        code, page = browser_request(browser)
        assert code == 503 and "Connection lost" in page
        assert f'role="timer">{elapsed(ended["elapsed"])}</strong>' in page
        assert 'disabled>New workout</button>' in page
        browser.pi.port = pi.server_port
        assert snapshot()["elapsed"] == ended["elapsed"]
    with serve(WorkoutBrowser(PiControl(pi.server_port, tokens["control"]))) as disconnected:
        assert browser_request(disconnected)[0] == 503
        assert browser_request(disconnected, path="/api/status")[0] == 503
    print("PASS manual plan + begin without audio, stale/unsafe rejects, visual cue, elapsed through rest and loss, finish, reconnect screen")


if __name__ == "__main__":
    main()
