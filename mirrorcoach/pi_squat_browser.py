"""Private loopback web control for the Pi's split workout service."""

import argparse
from getpass import getpass
from hashlib import sha256
from html import escape
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import json
from pathlib import Path
import re
from secrets import token_bytes
from urllib.parse import parse_qs

ASSETS = Path(__file__).with_name("workout_web")
ACTIONS = {"/squats": "/v1/squatting", **{
    f"/{action}": f"/v1/control/{action}" for action in ("save-plan", "begin", "next-set", "finish", "new-workout")
}}
PLAN_ACTIONS = {"/save-plan", "/begin"}
SETUP = {"waiting_plan", "waiting_readiness"}
RUNNING = {"active", "rest"}
DONE = {"complete", "stopped", "refused"}
FORM_ERROR = {
    "/squats": "The exercise list changed. Try selecting Squats again.",
    "/save-plan": "The plan could not be saved. Review the current plan and try again.",
    "/begin": "Review the saved plan and wait for a clear camera view before you begin.",
    "/next-set": "Wait for a clear camera view before starting the next set.",
    "/finish": "The workout state changed. Check the status before trying again.",
    "/new-workout": "Finish the current workout before starting another.",
}
READINESS_ORDER = ("video", "body", "center", "landmarks", "blur", "light", "audio", "microphone")


class PiUnavailable(Exception):
    pass


class PiRejected(Exception):
    pass


class PiControl:
    def __init__(self, port, token):
        self.port = port
        self.token = token

    def request(self, path, body=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=1.5)
        headers = {"Authorization": "Bearer " + self.token, "Content-Type": "application/json"}
        try:
            connection.request("GET" if body is None else "POST", path,
                               json.dumps(body) if body is not None else None, headers)
            response = connection.getresponse()
            if response.status in {400, 409}:
                raise PiRejected()
            if response.status != 200:
                raise PiUnavailable()
            return json.loads(response.read(65_537))
        except (OSError, HTTPException, ValueError) as error:
            raise PiUnavailable() from error
        finally:
            connection.close()

    def status(self):
        status = self.request("/v1/status")
        workout = status.get("workout") if isinstance(status, dict) else None
        if not isinstance(workout, dict) or "elapsed_seconds" not in workout:
            raise PiUnavailable()
        return status


def display_state(status):
    workout = status["workout"]
    stage = workout["stage"]
    return {"stage": stage, "connected": status["generation"] is not None, "revision": workout["revision"],
            "sets": workout["sets"], "reps": workout["reps"], "saved": workout["accepted_plan"],
            "can_begin": workout["can_begin"], "vision_ready": workout["vision_ready"],
            "elapsed": workout["elapsed_seconds"], "running": workout["timer_running"],
            "sets_done": status["sets_completed"], "current_reps": status["current_reps"],
            "audio_available": workout["voice_epoch"] is not None and workout["checks"]["audio"]["state"] == "green",
            "checks": [workout["checks"][name] for name in READINESS_ORDER],
            "cue": (workout["guidance"] or {}).get("text"), "message": workout["message"]}


def display_label(view):
    stage = view["stage"]
    if not view["connected"]:
        return "Waiting for glasses", "waiting"
    if stage == "active":
        return ("Live", "live") if view["vision_ready"] else ("Waiting for a clear view", "waiting")
    if stage == "rest":
        return "Resting", "waiting"
    if stage in DONE:
        return {"complete": "Complete", "stopped": "Ended", "refused": "Canceled"}[stage], "done"
    return ("Ready to begin", "live") if view["can_begin"] else ("Setup", "waiting")


def elapsed(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def page(view, message="", draft=None, *, demo=False):
    stage, connected = view["stage"], view["connected"]
    online = view.get("online", True)
    label, tone = display_label(view) if online else ("Connection lost", "waiting")
    saved = f"Saved plan · {view['saved'][0]} × {view['saved'][1]}" if view["saved"] else "Save a plan to unlock Begin workout."
    sets, reps = draft or (view["sets"], view["reps"])
    matches_saved = view["saved"] is not None and [str(sets), str(reps)] == list(map(str, view["saved"]))
    ticket = f'<input type="hidden" name="ticket" value="{escape(view.get("ticket", ""), quote=True)}">'

    def hidden(visible):
        return "" if visible else " hidden"

    def disabled(enabled):
        return "" if enabled and online else " disabled"

    checks = "".join(f'<li><span class="check-dot" data-state="{escape(row["state"])}"></span>'
                     f'<div><strong>{escape(row["label"])}</strong><small>{escape(row["reason"])}</small></div></li>'
                     for row in view["checks"])
    scripts = ('<script src="/demo.js" defer></script>' if demo else '') + '<script src="/workout.js" defer></script>'
    demo_notice = ('<p class="muted">Interactive demo. Reps and timing are simulated. '
                   'No camera or microphone needed.</p><noscript>Enable JavaScript to try the demo.</noscript>') if demo else ''
    refresh = '' if demo else '<a class="refresh" href="/">Refresh status</a>'
    preview_csp = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                   'script-src \'self\'; style-src \'self\'; connect-src \'none\'; '
                   'form-action \'none\'; base-uri \'none\'">') if demo else ''
    if demo:
        label, tone = "Demo", "waiting"
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{preview_csp}<title>Squats · PT Plus</title><link rel="stylesheet" href="/workout.css">{scripts}</head>
<body><main data-stage="{escape(stage)}">
<header><span class="brand">PT PLUS</span><span id="status" data-tone="{tone}" role="status">{escape(label)}</span></header>
<h1>Squats</h1>
{demo_notice}
<p role="alert" id="feedback"{hidden(bool(message))}>{escape(message)}</p>
<p id="connect-note"{hidden(not connected)}>Connect your glasses in the iPhone app, then return here.</p>
<section aria-label="Workout progress" class="stats">
  <div class="time"><span>Elapsed time</span><strong id="elapsed" role="timer">{elapsed(view['elapsed'])}</strong></div>
  <div><span>Sets done</span><strong id="sets-done">{view['sets_done']} <em>/ {view['sets']}</em></strong></div>
  <div><span>Reps this set</span><strong id="reps-done">{view['current_reps']} <em>/ {view['reps']}</em></strong></div>
</section>
<section aria-label="Workout controls" class="controls">
  <form method="post" action="/squats" id="select-form"{hidden(connected and stage == 'initialized')}>
    {ticket}<button type="submit" class="primary"{disabled(connected)}>Select Squats</button></form>
  <form method="post" action="/save-plan" id="plan-form" data-draft="{'true' if draft is not None else 'false'}"{hidden(stage in SETUP)}>
    {ticket}<div class="numbers"><label for="sets">Sets<input id="sets" name="sets" type="number" inputmode="numeric" min="1" max="8" step="1" required value="{escape(str(sets), quote=True)}"></label>
    <label for="reps">Reps per set<input id="reps" name="reps" type="number" inputmode="numeric" min="1" max="30" step="1" required value="{escape(str(reps), quote=True)}"></label></div>
    <p id="saved-plan">{escape(saved)}</p>
    <p id="start-hint"{hidden(view['saved'] is not None and not view['can_begin'])}>Get your full body in the mirror to begin.</p>
    <button type="submit"{disabled(True)}>Save plan</button>
    <button id="begin" class="primary" type="submit" formaction="/begin"{disabled(view['can_begin'] and matches_saved)}>Begin workout</button>
  </form>
  <div class="actions"{hidden(stage in SETUP | RUNNING | DONE)} id="workout-actions">
    <form method="post" action="/next-set" id="next-form"{hidden(stage == 'rest')}>{ticket}<button class="primary" type="submit"{disabled(view['vision_ready'])}>Start next set</button></form>
    <form method="post" action="/finish" id="finish-form"{hidden(stage in SETUP | RUNNING)}>{ticket}<button class="stop" type="submit"{disabled(True)}>{'Finish workout' if stage in RUNNING else 'Cancel setup'}</button></form>
    <form method="post" action="/new-workout" id="new-form"{hidden(stage in DONE)}>{ticket}<button class="primary" type="submit"{disabled(True)}>New workout</button></form>
  </div>
</section>
<p class="cue" role="status" id="guidance"{hidden(bool(view['cue']))}>{escape(view['cue'] or '')}</p>
<details><summary>{'Demo status' if demo else 'Readiness checks'}</summary><ul id="checks">{checks}</ul></details>
<p id="voice-note" class="muted"{hidden(online and connected and not view['audio_available'] and stage in SETUP | RUNNING)}>Voice unavailable. Use the controls on this page.</p>
{refresh}
</main></body></html>'''


class WorkoutBrowser(HTTPServer):
    def __init__(self, pi, port=0):
        self.pi = pi
        self.nonce = token_bytes(32)
        self.last_view = None
        super().__init__(("127.0.0.1", port), ControlPage)

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.server_port}"

    def token(self, status):
        binding = f"{status['generation']}:{status['workout']['revision']}"
        return hmac.new(self.nonce, binding.encode(), sha256).hexdigest()

    def view(self, status):
        self.last_view = {**display_state(status), "ticket": self.token(status)}
        return self.last_view

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address


class ControlPage(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def respond(self, code, body, media="text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def html(self, code, view, message="", draft=None):
        self.respond(code, page(view, message, draft).encode())

    def host_valid(self):
        return self.headers.get_all("Host") == [self.server.origin.removeprefix("http://")]

    def do_GET(self):
        if not self.host_valid() or self.headers.get("Sec-Fetch-Site") == "cross-site" and self.path != "/":
            self.respond(403, b"Unavailable")
            return
        assets = {"/workout.js": "text/javascript; charset=utf-8", "/workout.css": "text/css; charset=utf-8"}
        if self.path in assets:
            self.respond(200, (ASSETS / self.path[1:]).read_bytes(), assets[self.path])
            return
        if self.path not in {"/", "/api/status"}:
            self.respond(404, b"Unavailable")
            return
        try:
            view = self.server.view(self.server.pi.status())
        except PiUnavailable:
            if self.path == "/api/status":
                self.respond(503, b'{"error":"Pi unavailable"}', "application/json")
            else:
                self.unavailable()
            return
        if self.path == "/api/status":
            self.respond(200, json.dumps(view).encode(), "application/json")
        else:
            self.html(200, view)

    def unavailable(self, draft=None):
        neutral = {"stage": "initialized", "connected": False, "online": False, "saved": None,
                   "sets": 4, "reps": 6, "sets_done": 0, "current_reps": 0, "elapsed": 0,
                   "can_begin": False, "vision_ready": False, "audio_available": False, "checks": [], "cue": None}
        last = self.server.last_view
        view = neutral if last is None else {**last, "online": False, "cue": None, "ticket": ""}
        self.html(503, view, "Can't reach the Pi. Reconnect and refresh to check the workout.", draft)

    def do_POST(self):
        lengths = self.headers.get_all("Content-Length", [])
        if (self.path not in ACTIONS or not self.host_valid() or self.headers.get_all("Origin") != [self.server.origin]
                or self.headers.get("Sec-Fetch-Site") == "cross-site" or self.headers.get("Transfer-Encoding") is not None
                or self.headers.get("Content-Type") != "application/x-www-form-urlencoded"
                or len(lengths) != 1 or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= 192):
            self.respond(403, b"Use the workout controls on this page.")
            return
        draft = None
        try:
            form = parse_qs(self.rfile.read(int(lengths[0])).decode("ascii"), strict_parsing=True, max_num_fields=3)
            fields = {"ticket", "sets", "reps"} if self.path in PLAN_ACTIONS else {"ticket"}
            if form.keys() != fields or any(len(values) != 1 for values in form.values()):
                raise ValueError()
            body = {}
            if self.path in PLAN_ACTIONS:
                draft = form["sets"][0], form["reps"][0]
                if any(re.fullmatch(r"[0-9]{1,2}", n) is None for n in draft):
                    raise ValueError()
                sets, reps = map(int, draft)
                body = {"sets": sets, "reps": reps}
            status = self.server.pi.status()
            if status["generation"] is None or not hmac.compare_digest(form["ticket"][0], self.server.token(status)):
                self.html(409, self.server.view(status), "The plan or glasses changed. Review the current status and try again.", draft)
                return
            body.update(generation=status["generation"], revision=status["workout"]["revision"])
            self.server.pi.request(ACTIONS[self.path], body)
        except (ValueError, PiRejected):
            try:
                self.html(409, self.server.view(self.server.pi.status()), FORM_ERROR[self.path], draft)
            except PiUnavailable:
                self.unavailable(draft)
        except PiUnavailable:
            self.unavailable(draft)
        else:
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pi-port", type=int, default=8774)
    parser.add_argument("--port", type=int, default=8780)
    args = parser.parse_args()
    pi = PiControl(args.pi_port, getpass("Pi control token: "))
    with WorkoutBrowser(pi, args.port) as browser:
        print(f"Mirror PT controls at {browser.origin}", flush=True)
        browser.serve_forever()


if __name__ == "__main__":
    main()
