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
    "/begin": "Enable the camera and check your set and rep targets before continuing.",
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
            "manual_start_pending": workout.get("manual_start_pending", False),
            "voice_start_pending": workout.get("voice_start_pending", False),
            "readiness_waits_for_view": workout.get("readiness_waits_for_view", False),
            "camera_reacquiring": status.get("camera_reacquiring", False),
            "motion_ready": ((status["ready"] or status.get("holding_rep", False))
                             and not status.get("camera_reacquiring", False)),
            "tracking": status.get("tracking", {}),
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
        if view.get("camera_reacquiring"):
            return "Waiting to resume", "waiting"
        return ("Live", "live") if view["vision_ready"] else ("Waiting for a clear view", "waiting")
    if stage == "rest":
        return "Resting", "waiting"
    if view.get("manual_start_pending") or view.get("voice_start_pending"):
        return "Start queued", "waiting"
    if stage in DONE:
        return {"complete": "Complete", "stopped": "Ended", "refused": "Canceled"}[stage], "done"
    return ("Ready to begin", "live") if view["can_begin"] else ("Setup", "waiting")


def elapsed(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def page(view, message="", draft=None, *, demo=False, phone_camera=False, video_replay=False, manual_camera=False,
         live_layout=False):
    stage, connected = view["stage"], view["connected"]
    online = view.get("online", True)
    label, tone = display_label(view) if online else ("Connection lost", "waiting")
    sets, reps = draft or (view["sets"], view["reps"])
    ticket = f'<input type="hidden" name="ticket" value="{escape(view.get("ticket", ""), quote=True)}">'

    def hidden(visible):
        return "" if visible else " hidden"

    def disabled(enabled):
        return "" if enabled and online else " disabled"

    def plan_number(field, label, value, maximum):
        number = (f'<input id="{field}" name="{field}" type="number" inputmode="numeric"'
                  f' min="1" max="{maximum}" step="1" required value="{escape(str(value), quote=True)}">')
        return f'<label for="{field}">{label}{number}</label>'

    select = "" if manual_camera else f"""<form method="post" action="/squats" id="select-form"{hidden(connected and stage == 'initialized')}>
    {ticket}<button type="submit" class="primary"{disabled(connected)}>Select Squats</button></form>"""
    checks = "".join(f'<li><span class="check-dot" data-state="{escape(row["state"])}"></span>'
                     f'<div><strong>{escape(row["label"])}</strong><small>{escape(row["reason"])}</small></div></li>'
                     for row in (view["checks"][:6] if manual_camera else view["checks"]))
    pending = view.get("manual_start_pending") or view.get("voice_start_pending")
    live_start = ""
    plan_begin = f'<button id="begin" class="primary" type="submit" formaction="/begin"{disabled(view["can_begin"])}>Begin workout</button>'
    if phone_camera and not manual_camera:
        plan_begin = ""
        live_start = f"""<section id="manual-start" aria-label="Start workout"
            class="start-dock"{hidden(stage in SETUP)}>
          <p id="manual-start-status" role="status">{escape(view.get("message") or "")}</p>
          <button id="begin" class="primary" type="submit" form="plan-form" formaction="/begin"{disabled(connected and not pending)}>
            {'Start requested' if pending else 'Continue without voice'}</button>
          <button id="cancel-manual-start" type="submit" form="finish-form"{hidden(pending)}>Cancel setup</button>
        </section>"""
    scripts = ('<script src="/demo.js" defer></script>' if demo else '') + '<script src="/workout.js" defer></script>'
    source_tabs = ('<nav class="source-tabs" aria-label="Video source">'
                   '<strong aria-current="page">Live camera</strong><a href="/replay">Upload video</a></nav>'
                   if video_replay else '')
    camera = ""
    pose_check = ""
    audio_checks = ""
    voice = ""
    framing = "Get your full body in the mirror to begin."
    connect = "Connect your glasses in the iPhone app, then return here."
    if phone_camera:
        if manual_camera:
            if live_layout:
                scripts += '<script src="/coaching-log.js" defer></script>'
            scripts += '<script src="/live-count.js" defer></script>'
        scripts += '<script src="/camera.js" defer></script>'
        if not manual_camera:
            scripts += ('<meta name="voice-session" content="{{VOICE_KEY}}">'
                        '<script src="/captions.js" defer></script><script src="/voice-browser.js" defer></script>')
        framing = "Keep your whole body in the camera view to begin."
        connect = ""
        if not connected:
            label = "Camera off"
        camera_hint = ("Keep the camera steady with your squat movement visible." if manual_camera
                       else "Position the camera so your head and shoes are in view.")
        camera_button = "Enable camera and microphone"
        camera_status = f'<p id="camera-status" role="status">{camera_hint}</p>'
        stop_camera = '<button type="button" id="camera-off" class="stop" hidden>Stop camera</button>'
        camera_view = '<video id="camera-view" autoplay muted playsinline hidden></video>'
        if manual_camera:
            stop_camera = ""
            camera_button = "Resume camera" if stage == "active" else "Begin squat workout"
            if not live_layout:
                camera_view += '<canvas id="pose-landmarks" aria-hidden="true" hidden></canvas>'
                pose_check = ('<label><input type="checkbox" id="show-pose-landmarks" autocomplete="off"> '
                              'Show pose landmarks</label>')
            camera_view = f'<div class="camera-frame">{camera_view}</div>'
            if live_layout:
                camera_view = (f'<div class="camera-coaching">{camera_view}'
                               '<section class="coaching-log" aria-label="Coach activity">'
                               '<h2>Coach activity</h2><p id="live-coach-caption" role="status" class="cue" hidden></p>'
                               '<ol id="coaching-log" tabindex="0" aria-live="polite" '
                               'aria-label="Coaching detections"></ol></section></div>')
            audio_checks = ('<details id="live-audio-checks" hidden><summary>Audio checks</summary>'
                            '<button type="button" id="live-audio-retry" hidden>Enable count audio</button></details>'
                            '<p id="live-audio-status" class="muted" role="status" hidden></p>')
    if phone_camera and not manual_camera:
        voice = """<details id="voice-panel"><summary>Coach audio and microphone</summary>
<button type="button" id="enable">Enable coach audio</button>
<button type="button" id="speaker-test">Test speaker</button>
<button type="button" id="mic-enable" disabled>Enable microphone</button>
<button type="button" id="reply" disabled>Reply</button>
<button type="button" id="mute" disabled>Mute</button>
<label><input id="spoken-count" type="checkbox"> Speak rep counts</label>
<p id="voice-status" role="status">Coach audio and microphone turn on with the camera.</p>
<p id="voice-detail" role="status" class="muted"></p>
<p id="voice-plan" hidden></p></details>"""
    voice_reply = ('<button id="retry-plan" type="button" hidden>Try voice again</button>'
                   '<p id="plan-voice-help" class="muted" aria-live="polite" hidden></p>') if phone_camera and not manual_camera else ""
    voice_note = '' if manual_camera else (
        f'<p id="voice-note" class="muted"{hidden(online and connected and not view["audio_available"] and stage in SETUP | RUNNING)}>'
        'Voice unavailable. Use the controls on this page.</p>')
    demo_notice = ('<p class="muted">Interactive demo. Reps and timing are simulated. '
                   'No camera or microphone needed.</p><noscript>Enable JavaScript to try the demo.</noscript>') if demo else ''
    refresh = '' if demo else '<a class="refresh" href="/">Refresh status</a>'
    preview_csp = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                   'script-src \'self\'; style-src \'self\'; connect-src \'none\'; '
                   'form-action \'none\'; base-uri \'none\'">') if demo else ''
    if demo:
        label, tone = "Demo", "waiting"
    if manual_camera:
        if online and stage in DONE:
            label, tone = ("Canceled" if stage == "refused" else "Workout complete"), "done"
        elif online and connected and stage == "active":
            if view.get("count_ready"):
                label, tone = ("Counting reps" if view["current_reps"] else "Ready to squat"), "live"
            else:
                label, tone = "Getting ready", "waiting"
        rep_progress = (f'<div class="rep-stat"><span id="reps-done-label">Reps counted</span>'
                        f'<strong id="reps-done">{view["current_reps"]}</strong></div>')
        setup_form = ""
        next_form = ""
        show_finish = stage in RUNNING
    else:
        rep_progress = f"""<div class="rep-stat"><span id="reps-done-label">Reps this set</span>
    <strong id="reps-done">{view["current_reps"]} <em>/ {view["reps"]}</em></strong></div>
  <div><span>Sets done</span><strong id="sets-done">{view["sets_done"]} <em>/ {view["sets"]}</em></strong></div>"""
        saved = (f"Saved plan · {view['saved'][0]} × {view['saved'][1]}" if view["saved"]
                 else "Set your targets, then tap Begin workout.")
        setup_form = f"""<form method="post" action="/save-plan" id="plan-form" data-draft="{'true' if draft is not None else 'false'}"{hidden(stage in SETUP)}>
    {ticket}<div class="numbers">{plan_number("sets", "Sets", sets, 8)}
    {plan_number("reps", "Reps per set", reps, 30)}</div>
    <p id="saved-plan">{escape(saved)}</p>
    <p id="start-hint"{hidden(not view["can_begin"])}>{framing}</p>
{voice_reply}
    <button type="submit"{disabled(True)}>Save plan</button>
    {plan_begin}
  </form>"""
        next_form = (f'<form method="post" action="/next-set" id="next-form"{hidden(stage == "rest")}>{ticket}'
                     f'<button class="primary" type="submit"{disabled(view["vision_ready"])}>Start next set</button></form>')
        show_finish = stage in SETUP | RUNNING and not (phone_camera and pending)
    progress = f"""<section id="workout-progress" aria-label="Workout progress" class="stats"{hidden(stage in RUNNING | {"complete", "stopped"})}>
  {rep_progress}
  <div class="time"><span>Elapsed time</span><strong id="elapsed" role="timer">{elapsed(view['elapsed'])}</strong></div>
</section>"""
    if phone_camera:
        camera_display = f'<div class="camera-workout-focus">{camera_view}{progress}</div>' if live_layout else camera_view
        camera = f"""<section class="camera-panel" aria-label="Live camera">
{camera_display}
{camera_status if manual_camera else ''}
<label for="camera-facing">Camera</label>
<select id="camera-facing">
  <option value="default" selected>Default camera</option>
  <option value="user">Front camera</option>
  <option value="environment">Rear camera</option>
</select>
{'' if manual_camera else camera_status}
<p id="camera-detail" role="status" class="muted"></p>
{'' if manual_camera else '<p id="counting-status" role="status" class="muted"></p>'}
<button type="button" id="camera-on" class="primary"{hidden(not manual_camera or stage not in DONE)}>{camera_button}</button>
{stop_camera}</section>"""
    brand = '<span class="brand">PT PLUS</span>'
    heading = '<h1>Squats</h1>'
    if live_layout:
        brand = f'<div class="live-heading">{brand}{heading}</div>'
        heading = ''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffffff">
{preview_csp}<title>Squats · PT Plus</title><link rel="stylesheet" href="/workout.css">{scripts}</head>
<body><main data-stage="{escape(stage)}"{' data-phone-camera' if phone_camera else ''}{' data-manual-camera' if manual_camera else ''}{' data-live-layout' if live_layout else ''}>
<header>{brand}<span id="status" data-tone="{tone}" role="status">{escape(label)}</span></header>
{'<p id="listening-indicator" class="listening-indicator" role="status" aria-atomic="true" hidden>Listening — speak now</p>' if phone_camera and not manual_camera else ''}
{heading}
{demo_notice}
<p role="alert" id="feedback"{hidden(bool(message))}>{escape(message)}</p>
<p id="connect-note"{hidden(bool(connect) and not connected)}>{connect}</p>
{source_tabs}
<div class="workout-layout">
<div class="workout-main">
{'' if live_layout else progress}
{camera}
{'<div role="status" aria-label="Coach" id="coach-caption" class="cue" hidden></div>' if phone_camera and not manual_camera else ''}
{'<p id="voice-heard" class="muted" aria-live="polite" hidden></p>' if phone_camera and not manual_camera else ''}

<section aria-label="Workout controls" class="controls">
  {select}
  {setup_form}
  <div class="actions"{hidden(stage in SETUP | RUNNING | DONE)} id="workout-actions">
    {next_form}
    <form method="post" action="/finish" id="finish-form"{hidden(show_finish)}>{ticket}<button class="stop" type="submit"{disabled(True)}>{'Finish workout' if stage in RUNNING else 'Cancel setup'}</button></form>
    <form method="post" action="/new-workout" id="new-form"{hidden(stage in DONE)}>{ticket}<button class="primary" type="submit"{disabled(True)}>New workout</button></form>
  </div>
</section>
{voice}
<p class="cue" role="status" id="guidance"{hidden(bool(view['cue']))}>{escape(view['cue'] or '')}</p>
{'<p id="live-coach-caption" role="status" class="cue" hidden></p>' if phone_camera and manual_camera and not live_layout else ''}
{live_start}
</div>
<aside class="workout-side">
<details id="readiness-panel"><summary>{'Demo status' if demo else 'Camera checks' if manual_camera else 'Readiness checks'}</summary>{pose_check}<ul id="checks">{checks}</ul></details>
{audio_checks}
{voice_note}
{refresh}
</aside>
</div>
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
    allow_queued_start = False
    media_policy = ""

    def log_message(self, *_):
        pass

    def respond(self, code, body, media="text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; "
                         f"connect-src 'self'; {self.media_policy}form-action 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def html(self, code, view, message="", draft=None):
        self.respond(code, page(view, message, draft).encode())

    def host_valid(self):
        return self.headers.get_all("Host") == [self.server.origin.removeprefix("http://")]

    def get_origin_valid(self):
        return self.headers.get("Sec-Fetch-Site") != "cross-site" or self.path == "/"

    def post_origin_valid(self):
        return (self.headers.get_all("Origin") == [self.server.origin]
                and self.headers.get("Sec-Fetch-Site") != "cross-site")

    def do_GET(self):
        if not self.host_valid() or not self.get_origin_valid():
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
        if (self.path not in ACTIONS or not self.host_valid() or not self.post_origin_valid()
                or self.headers.get("Transfer-Encoding") is not None
                or self.headers.get("Content-Type") != "application/x-www-form-urlencoded"
                or len(lengths) != 1 or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= 192):
            self.respond(403, b"Use the workout controls on this page.")
            return
        draft = None
        continuous_begin = False
        try:
            form = parse_qs(self.rfile.read(int(lengths[0])).decode("ascii"), strict_parsing=True, max_num_fields=3)
            app = getattr(self.server.pi, "app", None)
            continuous_begin = self.path == "/begin" and getattr(app, "continuous_counting", False)
            plan_action = self.path in PLAN_ACTIONS and not continuous_begin
            fields = {"ticket", "sets", "reps"} if plan_action else {"ticket"}
            if form.keys() != fields or any(len(values) != 1 for values in form.values()):
                raise ValueError()
            body = {}
            if plan_action:
                draft = form["sets"][0], form["reps"][0]
                if any(re.fullmatch(r"[0-9]{1,2}", n) is None for n in draft):
                    raise ValueError()
                sets, reps = map(int, draft)
                body = {"sets": sets, "reps": reps}
            if self.path == "/begin" and self.allow_queued_start and not continuous_begin:
                if self.server.lease is None:
                    raise ValueError("Enable the camera before continuing")
                body["when_framed"] = True
            status = self.server.pi.status()
            if status["generation"] is None or not hmac.compare_digest(form["ticket"][0], self.server.token(status)):
                message = ("The camera or workout changed. Try again." if continuous_begin
                           else "The plan or glasses changed. Review the current status and try again.")
                self.html(409, self.server.view(status), message, draft)
                return
            workout = status["workout"]
            if self.path == "/begin" and not self.allow_queued_start and not continuous_begin:
                if (workout["stage"] != "waiting_readiness" or not workout["can_begin"]
                        or tuple(workout["accepted_plan"] or ()) != (sets, reps)):
                    self.html(409, self.server.view(status),
                              "Review the saved plan and wait for a clear camera view before you begin.", draft)
                    return
            body.update(generation=status["generation"], revision=workout["revision"])
            self.server.pi.request(ACTIONS[self.path], body)
        except (ValueError, PiRejected):
            try:
                message = ("Could not start the squat workout. Try again." if continuous_begin
                           else FORM_ERROR[self.path])
                self.html(409, self.server.view(self.server.pi.status()), message, draft)
            except PiUnavailable:
                self.unavailable(draft)
        except PiUnavailable:
            self.unavailable(draft)
        else:
            self.action_success()

    def action_success(self):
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
