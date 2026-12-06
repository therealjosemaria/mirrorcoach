"""Loopback-only development entry point for native Pi squat transport."""

import argparse
from base64 import b64decode
from dataclasses import replace
from getpass import getpass
from hashlib import sha256
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import re
import time
from uuid import UUID, uuid4

from .pi_squat_guided import FRAME_CHECKS, GuidedSquat
from .pi_squat_session import CUES, Observation, PiSquatSession
from .pi_squat_split_voice import SplitVoiceSquat

MAX_BODY = 200_000
MAX_JPEG = 140_000
NONCE = re.compile(r"[a-fA-F0-9]{32}")
TOKEN = re.compile(r"[A-Za-z0-9_-]{32,128}")
ROLE_ROUTES = {
    "/v1/status": ("control", "relay", "voice"),
    "/v1/probe": ("relay",),
    "/v1/preview": ("relay",),
    "/v1/frame": ("relay",),
    "/v1/phone-checks": ("relay",),
    "/v1/voice-played": ("relay",),
    "/v1/tick": ("control", "relay"),
    "/v1/squatting": ("control",),
    "/v1/end": ("control",),
    "/v1/control/save-plan": ("control",),
    "/v1/control/begin": ("control",),
    "/v1/control/next-set": ("control",),
    "/v1/control/finish": ("control",),
    "/v1/control/new-workout": ("control",),
    "/v1/voice-connection": ("voice",),
    "/v1/voice-reply": ("voice",),
    "/v1/voice-request": ("relay",),
    "/v1/voice-retry-plan": ("relay",),
    "/v1/voice-reserve": ("relay",),
}


class SquatDevelopment:
    def __init__(self, pose=None, *, sets=4, reps=6, clock=None, split_voice=False, phone_tracking=False,
                 replay_tracking=False, auto_start_voice_plan=False, manual_counting=False,
                 continuous_counting=False):
        if continuous_counting and not (split_voice and manual_counting):
            raise ValueError("Continuous counting requires the manual live controls")
        self.pose = pose
        self.phone_tracking = phone_tracking
        self.replay_tracking = replay_tracking
        self.session = PiSquatSession(phone_tracking=phone_tracking, replay_tracking=replay_tracking)
        self.split_voice = split_voice
        self.manual_counting = manual_counting
        self.continuous_counting = continuous_counting
        # Browser-side reminder history is scoped to a workout, not to a
        # camera generation, cookie, authorization token, or person identity.
        self.workout_id = str(uuid4())
        self.guided = (SplitVoiceSquat(sets, reps, auto_start_voice_plan=auto_start_voice_plan,
                                       manual_counting=manual_counting, continuous_counting=continuous_counting)
                       if split_voice else GuidedSquat(sets, reps))
        self.clock = clock if clock is not None else time.monotonic
        self.diagnostic_id = uuid4().hex[:12]
        self.diagnostic_last_time = float("-inf")
        self.live_torso_coach = None
        self.live_stance_hip = None

    def status(self):
        return self.snapshot(self.clock())

    def reset_live_workout(self):
        """Clear the component state only at a genuinely new workout."""
        self.workout_id = str(uuid4())
        for coach in (self.live_stance_hip, self.live_torso_coach):
            if coach is not None:
                getattr(coach, "reset_workout", coach.reset)()

    def snapshot(self, now, events=()):
        return {**self.session.status(now, events),
                "workout": {**self.guided.status(now, self.session), "workout_id": self.workout_id}}

    @staticmethod
    def measurements(raw, allowed):
        if not isinstance(raw, dict) or not raw.keys() <= set(allowed):
            raise ValueError("Invalid readiness checks")
        for item in raw.values():
            if (not isinstance(item, dict) or set(item) != {"state", "reason"}
                    or item["state"] not in {"green", "red", "unknown"}
                    or not isinstance(item["reason"], str) or not 0 < len(item["reason"]) <= 180):
                raise ValueError("Invalid readiness result")
        return raw

    def dispatch(self, path, body):
        now = self.clock()
        if path == "/v1/probe":
            nonce = body.get("nonce")
            if not isinstance(nonce, str) or NONCE.fullmatch(nonce) is None:
                raise ValueError("A 16-byte hexadecimal nonce is required")
            return {"nonce": nonce, "sha256": sha256(bytes.fromhex(nonce)).hexdigest()}
        if self.manual_counting and path.startswith("/v1/voice-"):
            raise ValueError("Live counting uses the on-screen controls")
        generation = str(UUID(body["generation"]))
        events = []
        include_landmarks = False
        correction_evidence = {"stance": "unknown", "hips": "unknown", "torso": "unknown"}
        if path == "/v1/preview":
            replaced = generation != self.session.generation
            self.session.preview(generation)
            if replaced and self.pose is not None:
                self.pose.reset()
            if replaced:
                if self.live_torso_coach is not None:
                    self.live_torso_coach.reset()
                if self.live_stance_hip is not None:
                    self.live_stance_hip.reset()
            if replaced:
                self.guided.checks.reset_camera()
                if self.split_voice:
                    self.guided.camera_replaced()
                    self.guided.checks.update_phone({"audio": {"state": "unknown", "reason": "New bridge audio route is unverified."}})
        else:
            if generation != self.session.generation:
                raise ValueError("Old or unknown preview generation")
            if path == "/v1/begin":
                if self.split_voice or self.guided.enabled:
                    raise ValueError("The current plan requires explicit consent")
                self.session.begin(now)
            elif path == "/v1/finish":
                if self.guided.enabled:
                    raise ValueError("Use planned completion or End Workout")
                events = [self.session.finish_set(now)]
            elif path == "/v1/end":
                self.session = PiSquatSession(phone_tracking=self.phone_tracking, replay_tracking=self.replay_tracking)
                self.guided.reset()
                self.reset_live_workout()
            elif path == "/v1/squatting":
                if self.session.started:
                    raise ValueError("End the open session")
                if self.split_voice:
                    events = self.guided.select_workout(now, self.session)
                else:
                    self.guided.select()
            elif path == "/v1/phone-checks":
                self.guided.checks.update_phone(self.measurements(body["checks"], ("audio", "microphone")))
            elif path == "/v1/prompt":
                if self.split_voice:
                    raise ValueError("Playback acknowledgement is required")
                self.guided.open_prompt(now, self.session)
            elif path == "/v1/reply":
                if self.split_voice:
                    raise ValueError("Use the split-voice entry point")
                if self.pose is not None and body.get("source") == "injected":
                    raise ValueError("Injected replies are for the synthetic service")
                events = self.guided.reply(body, now, self.session)
            elif self.split_voice and path == "/v1/voice-connection":
                epoch = body["voice_epoch"]
                if epoch is None:
                    if body.get("previous_epoch") != self.guided.voice_epoch:
                        raise ValueError("Old voice worker")
                else:
                    epoch = str(UUID(epoch))
                events = self.guided.change_voice_epoch(epoch, now, self.session)
            elif self.split_voice and path == "/v1/voice-played":
                events = self.guided.acknowledge_playback(body, now, self.session)
            elif self.split_voice and path == "/v1/voice-request":
                events = self.guided.open_workout_reply(body["voice_epoch"], now, self.session)
            elif self.split_voice and path == "/v1/voice-retry-plan":
                events = self.guided.retry_plan_from_browser(body["voice_epoch"], now, self.session)
            elif self.split_voice and path == "/v1/voice-reserve":
                events = self.guided.reserve_browser_reply(body["voice_epoch"], body["prompt_id"], now, self.session)
            elif self.split_voice and path == "/v1/voice-reply":
                events = self.guided.voice_reply(body, now, self.session)
            elif self.split_voice and path == "/v1/control/save-plan":
                events = self.guided.save_browser_plan(body["sets"], body["reps"], body["revision"], now, self.session)
            elif self.continuous_counting and path == "/v1/control/begin":
                if set(body) != {"generation", "revision"}:
                    raise ValueError("Start accepts only the current workout ticket")
                events = self.guided.start_continuous_from_browser(body["revision"], now, self.session)
            elif self.split_voice and path == "/v1/control/begin":
                events = self.guided.begin_from_browser(
                    body["sets"], body["reps"], body["revision"], now, self.session,
                    when_framed=body.get("when_framed") is True,
                )
            elif self.split_voice and path == "/v1/control/next-set":
                events = self.guided.next_set_from_browser(body["revision"], now, self.session)
            elif self.split_voice and path == "/v1/control/finish":
                events = self.guided.finish_from_browser(body["revision"], now, self.session)
            elif self.split_voice and path == "/v1/control/new-workout":
                self.guided.check_revision(body["revision"])
                self.guided.reset_workout(self.session)
                self.reset_live_workout()
            elif path == "/v1/tick":
                events = self.guided.tick(now, self.session)
            elif path == "/v1/frame":
                sequence, seconds = body["sequence"], body["seconds"]
                self.session.check_frame(generation, sequence, seconds)
                browser_counting = getattr(self.pose, "browser_counting", False) is True
                if self.pose is None:
                    if "jpeg" in body or type(body["framed"]) is not bool or type(body.get("rest_confirmed", False)) is not bool:
                        raise ValueError("Expected a synthetic observation")
                    cue = body.get("cue")
                    if cue is not None and (not isinstance(cue, str) or cue not in CUES):
                        raise ValueError("Unsupported synthetic cue")
                    quality = self.measurements(body.get("quality", {}), FRAME_CHECKS)
                    observed = Observation(body.get("angle"), body["framed"], body.get("rest_confirmed", False), cue, quality)
                else:
                    fields = {"generation", "sequence", "seconds", "jpeg"}
                    include_landmarks = self.continuous_counting and body.get("include_landmarks") is True
                    if include_landmarks:
                        fields.add("include_landmarks")
                    if set(body) != fields:
                        raise ValueError("Unexpected camera frame metadata")
                    image = b64decode(body["jpeg"], validate=True)
                    if not 0 < len(image) <= MAX_JPEG:
                        raise ValueError("JPEG exceeded the transport budget")
                    options = {"include_landmarks": True} if include_landmarks else {}
                    if self.live_torso_coach is not None or self.live_stance_hip is not None:
                        options["coaching_sample"] = True
                    if (self.continuous_counting and getattr(self.pose, "live_continuity", False)
                            and now - self.diagnostic_last_time >= .3):
                        options["diagnostic_sample"] = True
                    if ((self.phone_tracking or browser_counting) and self.guided.stage in {"active", "rest"}
                            and not self.session.camera_reacquiring):
                        options["allow_upper_occlusion"] = True
                    if browser_counting:
                        options["frame_time"] = seconds
                    observed = self.pose(image, **options)
                if self.guided.enabled:
                    self.guided.checks.update_frame(observed.quality or {}, confirmed_crop=observed.confirmed_crop)
                    # A detected pose can retain measured motion near the frame edge.
                    # A framing warning remains visible; missing landmarks still fail closed.
                    near_edge = (self.guided.stage == "active" and observed.replay_clear_landmarks_near_edge)
                    center_is_advice = ((self.phone_tracking or browser_counting) and self.guided.stage in {"active", "rest"}
                                        and (observed.full_body_landmarks_inside or observed.upper_body_occluded))
                    allowed = self.guided.checks.motion_allowed(
                        replay_clear_landmarks_near_edge=near_edge, center_is_advice=center_is_advice,
                    )
                    if center_is_advice and allowed and self.guided.checks.latest["center"]["state"] == "red":
                        self.session.tracking["center_only_frames"] += 1
                    if self.phone_tracking and allowed and observed.upper_body_occluded:
                        self.session.tracking["upper_body_occluded_frames"] += 1
                    observed = replace(observed, framed=observed.framed and allowed, rest_confirmed=False)
                now = self.clock()
                events = self.session.receive(generation, sequence, seconds, now, observed)
                if observed.replay_view_changed:
                    if self.live_torso_coach is not None:
                        self.live_torso_coach.reset()
                    if self.live_stance_hip is not None:
                        self.live_stance_hip.reset()
                if self.session.started and self.guided.stage == "active" and observed.coaching_input is not None:
                    data = observed.coaching_input
                    cues = []
                    if self.live_stance_hip is not None:
                        try:
                            cues.extend(self.live_stance_hip.observe(seconds, data, self.session))
                            for component in ("stance", "hips"):
                                evidence = getattr(self.live_stance_hip, "last_evidence", {}).get(component)
                                if evidence in ("warranted", "cleared", "unknown"):
                                    correction_evidence[component] = evidence
                        except (ValueError, TypeError, IndexError, ArithmeticError):
                            self.live_stance_hip.reset()
                    if self.live_torso_coach is not None:
                        points, world, size, quality = data
                        try:
                            torso = self.live_torso_coach.observe(points, world, size, quality, seconds,
                                                                  generation, self.session.current + sum(self.session.previous_sets),
                                                                  standing=(self.session.armed and not self.session.lowered
                                                                            and self.session.framed))
                        except (ValueError, TypeError, IndexError, ArithmeticError):
                            self.live_torso_coach.reset()
                            torso = {}
                        if torso.get("correction"):
                            cues.append({"component": "torso", "text": torso["correction"]})
                        if torso.get("status") in ("warranted", "cleared", "unknown"):
                            correction_evidence["torso"] = torso["status"]
                    for cue in cues:
                        events.append(self.session.event("correction", cue["text"]))
                if self.continuous_counting and observed.diagnostic_sample is not None:
                    checks = observed.quality or {}
                    issues = {name: checks[name]["reason"] for name in FRAME_CHECKS
                              if name in checks and checks[name]["state"] != "green"}
                    print(json.dumps({"event": "squat_tracking", "id": self.diagnostic_id,
                                          "frame_time": round(seconds, 2), "count": self.session.current,
                                          "started": self.session.started,
                                          "usable": observed.framed, "has_angle": observed.angle is not None,
                                          "armed": self.session.armed, "lowered": self.session.lowered,
                                          "profile": getattr(self.pose, "counting_profile", None),
                                          "missing_landmarks": observed.missing_count_landmarks,
                                          "issues": issues, "sample": observed.diagnostic_sample,
                                          "gaps_s": [None if value is None else round(value, 3)
                                                     for value in self.session.delivery_gaps],
                                          "motion_diagnostics": self.session.take_motion_diagnostics()},
                                         separators=(",", ":")), flush=True)
                    self.diagnostic_last_time = now
                if self.guided.enabled:
                    events = self.guided.process(now, self.session, events)
            else:
                raise ValueError("Unknown route")
        if self.split_voice:
            self.guided.record_guidance(now, events)
        result = self.snapshot(now, events)
        if path == "/v1/frame" and self.continuous_counting:
            result["correction_evidence"] = correction_evidence
        if include_landmarks:
            result["landmarks"] = observed.landmarks
        return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def respond(self, status, body, media="application/json"):
        payload = json.dumps(body, allow_nan=False).encode() if media == "application/json" else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def allowed(self, authenticated=True):
        if self.headers.get_all("Host") != [f"127.0.0.1:{self.server.server_port}"]:
            self.respond(421, {"error": "Unexpected Host"})
            return False
        if self.headers.get("Origin") is not None or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.respond(403, {"error": "Browser state changes and cross-site requests are unavailable"})
            return False
        if authenticated:
            values = self.headers.get_all("Authorization", [])
            if len(values) != 1 or not self.server.authorized(self.path, values[0].encode()):
                self.respond(401, {"error": "Unauthorized"})
                return False
        return True

    def do_GET(self):
        if not self.allowed(self.path != "/"):
            return
        if self.path == "/":
            mode = "Synthetic observations" if self.server.app.pose is None else "Pi Full pose model"
            self.respond(200, "<!doctype html><meta charset=utf-8><title>Mirror PT · Pi status</title>"
                         "<h1>Mirror PT · Pi status</h1><p>Development endpoint available.</p>"
                         f"<p>{mode} · loopback only</p>", "text/html; charset=utf-8")
        elif self.path == "/v1/status":
            self.respond(200, self.server.app.status())
        else:
            self.respond(404, {"error": "Unknown route"})

    def do_POST(self):
        if not self.allowed():
            return
        try:
            sizes = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(sizes) != 1 or not sizes[0].isdigit():
                raise ValueError("One bounded Content-Length is required")
            if self.headers.get("Content-Type") != "application/json" or not 0 < int(sizes[0]) <= MAX_BODY:
                raise ValueError("Expected bounded JSON")
            payload = json.loads(self.rfile.read(int(sizes[0])))
            if not isinstance(payload, dict):
                raise ValueError("Expected JSON object")
            result = self.server.app.dispatch(self.path, payload)
        except (ValueError, TypeError, KeyError, AttributeError, OSError):
            self.respond(400, {"error": "Invalid request, stale stream, or unavailable session transition"})
        else:
            self.respond(200, result)


class DevelopmentServer(HTTPServer):
    request_queue_size = 1

    def __init__(self, port, token, app):
        tokens = token if app.split_voice else {"legacy": token}
        roles = {"control", "relay", "voice"} if app.split_voice else {"legacy"}
        if (not isinstance(tokens, dict) or tokens.keys() != roles
                or not all(isinstance(v, str) and TOKEN.fullmatch(v) for v in tokens.values())
                or len(set(tokens.values())) != len(tokens)):
            raise ValueError("Use distinct 32–128 character temporary development tokens")
        self.app = app
        self.authorizations = {role: ("Bearer " + value).encode() for role, value in tokens.items()}
        super().__init__(("127.0.0.1", port), Handler)

    def authorized(self, path, value):
        roles = ROLE_ROUTES.get(path, ()) if self.app.split_voice else ("legacy",)
        return any(hmac.compare_digest(value, self.authorizations[role]) for role in roles)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8774)
    parser.add_argument("--pose-model")
    parser.add_argument("--sets", type=int, default=4)
    parser.add_argument("--reps", type=int, default=6)
    parser.add_argument("--split-voice", action="store_true")
    args = parser.parse_args()
    token = ({role: getpass(f"Temporary {role} token: ") for role in ("control", "relay", "voice")}
             if args.split_voice else getpass("Temporary local test token: "))
    pose = None
    if args.pose_model:
        from .pi_squat_pose import PiSquatPose

        pose = PiSquatPose(args.pose_model)
    try:
        app = SquatDevelopment(pose, sets=args.sets, reps=args.reps, split_voice=args.split_voice)
        with DevelopmentServer(args.port, token, app) as server:
            print(f"Mirror PT development status at http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if pose is not None:
            pose.close()


if __name__ == "__main__":
    main()
