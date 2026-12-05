#!/usr/bin/env python3
"""Replay a local squat video through the PT Plus live session on the Pi.

The session, pose adapter and live coaches are configured like
apps/pt-plus-live/public_workout.py. Frames are sampled at 12 fps and sent in
camera.js batches: at most three queued frames, none older than 400 ms and one
request in flight. Network delay is simulated by advancing the session clock;
pose inference runs in real time on this machine. Each discarded movement is
reported with its reason.

This is a development check with recorded video and simulated delivery. It is
not a phone, camera, audio or network test. Keep videos and traces out of Git.

Example:
    ~/.local/share/pt-plus/pose-1.2.3.DBp7GS2t/venv/bin/python -B scripts/replay_pt_plus_live.py \
        --video squats.mp4 --start 140 --duration 60 --rtt-ms 290 --jitter-ms 60
"""

import argparse
import base64
from contextlib import redirect_stdout
import inspect
from io import BytesIO, StringIO
import json
import linecache
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from uuid import uuid4

FPS = 12
MAX_QUEUED = 3
MAX_QUEUE_AGE = .4
MAX_WIRE_BYTES = 140_000
BANK_SHA256 = "6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74"
POSE_DIR = Path.home() / ".local/share/pt-plus/pose-1.2.3.DBp7GS2t"
ROOT = Path(__file__).resolve().parents[1]


def sample_video(video, start, duration):
    from PIL import Image

    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(video)],
                           capture_output=True, text=True, check=True).stdout
    width, height = map(int, probe.strip().split(",")[:2])
    # camera.js limits the long side to 480 pixels and encodes JPEG at quality 0.70.
    scale = min(1, 480 / max(width, height))
    size = round(width * scale), round(height * scale)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(video),
                          "-vf", f"fps={FPS},scale={size[0]}:{size[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    step = size[0] * size[1] * 3
    frames = []
    for offset in range(0, len(raw) - step + 1, step):
        buffer = BytesIO()
        Image.frombytes("RGB", size, raw[offset:offset + step]).save(buffer, "JPEG", quality=70)
        frames.append(buffer.getvalue())
    return frames


class Network:
    def __init__(self, rtt_ms, jitter_ms, seed, spike_ms=0., spike_rate=0.):
        self.random = random.Random(seed)
        self.half = rtt_ms / 2000
        self.jitter = jitter_ms / 1000
        self.spike = spike_ms / 1000
        self.spike_rate = spike_rate

    def one_way(self):
        delay = self.half + self.random.gauss(0, self.jitter)
        if self.spike_rate and self.random.random() < self.spike_rate:
            delay += self.spike
        return max(.001, delay)


class TimedPose:
    def __init__(self, pose):
        self.pose = pose
        self.last = None
        self.seconds = []

    def __getattr__(self, name):
        return getattr(self.pose, name)

    def __call__(self, *args, **kwargs):
        started = time.perf_counter()
        observed = self.pose(*args, **kwargs)
        self.seconds.append(time.perf_counter() - started)
        self.last = observed
        return observed


def classify(source, values):
    if "replay_view_changed" in source:
        return "view_changed"
    if "upper_leg" in source or "upper_gap" in source:
        return "upper_leg_gap"
    if "REPLAY_PROFILE_ANKLE_GAP" in source:
        return "ankle_gap"
    if "disconnected or not framed" in source:
        return "frame_gap" if values.get("disconnected") else "not_framed"
    if "confirm_upright and not fresh_motion" in source:
        return "upright_not_fresh"
    return "other: " + source.strip()[:70]


def trace_resets(session_class, records, pose):
    original = session_class._reset_motion

    def traced(self, *args, **kwargs):
        caller = inspect.currentframe().f_back
        if self.started and caller.f_code.co_name in ("receive", "_receive"):
            values = caller.f_locals
            reason = args[0] if args else kwargs.get("reason")
            if reason is None:
                reason = classify(linecache.getline(caller.f_code.co_filename, caller.f_lineno - 1), values)
            observation = values.get("observation")
            quality = {name: row.get("state") for name, row in ((observation.quality or {}) if observation else {}).items()
                       if row.get("state") != "green"}
            previous = values.get("self").trusted_motion
            records.append({"time_s": self.frame_time, "reason": reason, "armed": self.armed,
                            "lowered": self.lowered, "in_flex": bool(self.counter._in_flex_phase),
                            "gap_s": round(values["gap"], 3) if isinstance(values.get("gap"), float) else None,
                            "limit_s": values.get("limit"), "angle": getattr(observation, "angle", None),
                            "profile": getattr(pose, "counting_profile", None), "problems": quality,
                            "trusted": previous is not None})
        return original(self, *args, **kwargs)

    session_class._reset_motion = traced


def build(root, clock, pose_dir):
    sys.path[:0] = [str(root), str(root / "apps" / "pt-plus-live")]
    from mirrorcoach.live_stance_hip import LiveStanceHip
    from mirrorcoach.live_torso_coaching import LiveTorsoCoach
    from mirrorcoach.pi_squat_pose import PiSquatPose
    from mirrorcoach.pi_squat_service import SquatDevelopment
    from mirrorcoach.pi_squat_session import PiSquatSession
    from mirrorcoach.reference_posture import ReferencePostureModel

    # The same configuration as WorkoutContext(manual_live=True, continuous_live=True).
    app = SquatDevelopment(reps=6, sets=4, split_voice=True, phone_tracking=True, auto_start_voice_plan=False,
                           manual_counting=True, continuous_counting=True, clock=clock)
    app.live_stance_hip = LiveStanceHip()
    app.live_torso_coach = LiveTorsoCoach(ReferencePostureModel.load(
        pose_dir / "reference-posture.json", expected_sha256=BANK_SHA256))
    app.pose = TimedPose(PiSquatPose(str(pose_dir / "pose_landmarker_full.task"), direct_view=True,
                                     frontal_profile=True, browser_counting=True, live_continuity=True))
    return app, PiSquatSession


def percentile(values, fraction):
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(fraction * len(ordered)))], 3) if ordered else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Checkout to test (default: this one)")
    parser.add_argument("--pose-dir", type=Path, default=POSE_DIR, help="Pinned Pi pose model and reference bank")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--start", type=float, default=0.)
    parser.add_argument("--duration", type=float, required=True)
    parser.add_argument("--rtt-ms", type=float, default=0.)
    parser.add_argument("--jitter-ms", type=float, default=0.)
    parser.add_argument("--spike-ms", type=float, default=0.)
    parser.add_argument("--spike-rate", type=float, default=0.)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--trace", type=Path, help="Write one JSON row per processed frame")
    parser.add_argument("--motion-gap", type=float, help="Experiment: override the live motion gap limit")
    args = parser.parse_args()

    frames = sample_video(args.video, args.start, args.duration)
    offset = [0.]

    def clock():
        return time.monotonic() + offset[0]

    app, session_class = build(args.root.resolve(), clock, args.pose_dir)
    if args.motion_gap is not None:
        app.session.active_frame_gap = args.motion_gap
    resets = []
    trace_resets(session_class, resets, app.pose)
    generation = str(uuid4())
    app.dispatch("/v1/preview", {"generation": generation})
    app.dispatch("/v1/control/begin", {"generation": generation, "revision": app.status()["workout"]["revision"]})
    network = Network(args.rtt_ms, args.jitter_ms, args.seed, args.spike_ms, args.spike_rate)
    sampling_start = clock()

    def captured(index):
        return sampling_start + index / FPS

    queue, next_index, sequence = [], 0, 0
    rows, batch_starts, arrival_gaps, capture_gaps = [], [], [], []
    last_arrival = last_capture = None
    while True:
        now = clock()
        while next_index < len(frames) and captured(next_index) <= now:
            queue.append(next_index)
            next_index += 1
            del queue[:-MAX_QUEUED]
        queue = [index for index in queue if now - captured(index) <= MAX_QUEUE_AGE]
        if not queue:
            if next_index >= len(frames):
                break
            offset[0] += captured(next_index) - now
            continue
        batch, size = [], 0
        while queue and size + len(frames[queue[0]]) + 8 <= MAX_WIRE_BYTES:
            batch.append(queue.pop(0))
            size += len(frames[batch[-1]]) + 8
        batch_starts.append(clock())
        offset[0] += network.one_way()
        for index in batch:
            milliseconds = round((captured(index) - sampling_start) * 1000)
            with redirect_stdout(StringIO()):
                result = app.dispatch("/v1/frame", {"generation": generation, "sequence": sequence,
                                                    "seconds": milliseconds / 1000,
                                                    "jpeg": base64.b64encode(frames[index]).decode()})
            sequence += 1
            arrival = app.session.arrival
            if last_arrival is not None:
                arrival_gaps.append(arrival - last_arrival)
                capture_gaps.append(milliseconds / 1000 - last_capture)
            last_arrival, last_capture = arrival, milliseconds / 1000
            observed = app.pose.last
            rows.append({"video_s": round(args.start + index / FPS, 3), "count": result["current_reps"],
                         "angle": None if observed.angle is None else round(observed.angle, 1),
                         "framed": observed.framed, "armed": app.session.armed, "lowered": app.session.lowered,
                         "profile": app.pose.counting_profile,
                         "problems": {name: row["state"] for name, row in (observed.quality or {}).items()
                                      if row["state"] != "green"},
                         "events": [(event["kind"], event["text"]) for event in result["events"]
                                    if event["kind"] in ("count", "correction")],
                         "evidence": result.get("correction_evidence"),
                         "checks": {row["label"]: row["state"] for row in result["workout"]["checks"].values()}
                         if isinstance(result["workout"].get("checks"), dict) else None})
        offset[0] += network.one_way()

    periods = [b - a for a, b in zip(batch_starts, batch_starts[1:])]
    for item in resets:
        item["video_s"] = round(args.start + item["time_s"], 3) if item["time_s"] is not None else None
    summary = {
        "root": str(args.root), "video": args.video.name, "start": args.start, "duration": args.duration,
        "motion_gap_s": app.session.active_frame_gap,
        "network": {"rtt_ms": args.rtt_ms, "jitter_ms": args.jitter_ms, "spike_ms": args.spike_ms,
                    "spike_rate": args.spike_rate, "seed": args.seed},
        "frames_sampled": len(frames), "frames_processed": len(rows),
        "final_count": rows[-1]["count"] if rows else None,
        "count_times": [row["video_s"] for row in rows for kind, _ in row["events"] if kind == "count"],
        "corrections": [(row["video_s"], text) for row in rows for kind, text in row["events"] if kind == "correction"],
        "pose_seconds": {"median": percentile(app.pose.seconds, .5), "p90": percentile(app.pose.seconds, .9)},
        "batch_period_s": {"median": percentile(periods, .5), "p90": percentile(periods, .9),
                           "max": percentile(periods, 1)},
        "arrival_gap_s": {"median": percentile(arrival_gaps, .5), "p90": percentile(arrival_gaps, .9),
                          "max": percentile(arrival_gaps, 1)},
        "capture_gap_s": {"median": percentile(capture_gaps, .5), "p90": percentile(capture_gaps, .9),
                          "max": percentile(capture_gaps, 1)},
        "reset_reasons": {reason: sum(item["reason"] == reason for item in resets)
                          for reason in sorted({item["reason"] for item in resets})},
        "discarded_motion": [item for item in resets if item["lowered"] or item["in_flex"]],
    }
    if args.trace:
        with args.trace.open("w") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
