"""Replay the original PoseRAC checkpoint with an explicit exercise, never a GT count.

No training. Uses the upstream network and Action_trigger from a separate MIT
checkout. Min/max normalization follows its 33-joint input contract. Whole-clip
and one-frame inference are reported separately; neither is form assessment.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

REVISION = "469590b611bde3595eaf163b517263da634e2096"


def count_channel(values, valid, trigger_type, enter, exit_, momentum):
    high = trigger_type("selected", enter, exit_)
    low = trigger_type("selected", enter, exit_)
    initial = current = None
    smooth, count = 0.5, 0
    events = []
    for index, (value, tracked) in enumerate(zip(values, valid)):
        if not tracked:
            high = trigger_type("selected", enter, exit_)
            low = trigger_type("selected", enter, exit_)
            initial = current = None
            smooth = 0.5
            continue
        smooth = float(value) * (1 - momentum) + smooth * momentum
        h, l = high(smooth), low(1 - smooth)
        if initial is None:
            initial = "high" if h else "low" if l else None
        completed = (initial == "high" and current == "high" and l) or (
            initial == "low" and current == "low" and h)
        if completed:
            count += 1
            events.append(index)
        if h:
            current = "high"
        elif l:
            current = "low"
    return count, events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--exercise", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--flip", action="store_true")
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "-C", str(args.source), "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        raise ValueError("Upstream source revision changed")
    import cv2
    import mediapipe as mp
    import numpy as np
    import torch
    import yaml
    torch.set_num_threads(4)
    sys.path.insert(0, str(args.source.resolve()))
    from model import PoseRAC, Action_trigger
    config = yaml.safe_load((args.source / "RepCount_pose_config.yaml").read_text())
    with (args.source / "all_action.csv").open() as stream:
        labels = {row["action"]: int(row["label"]) for row in csv.DictReader(stream)}
    if args.exercise not in labels:
        raise ValueError("Exercise is not covered by the published checkpoint")
    settings = config["PoseRAC"]
    model = PoseRAC(None, None, None, None, dim=settings["dim"], heads=settings["heads"],
                    enc_layer=settings["enc_layer"], learning_rate=settings["learning_rate"],
                    seed=settings["seed"], num_classes=len(labels), alpha=settings["alpha"])
    checkpoint = args.source / "best_weights_PoseRAC.pth"
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(weights, strict=True)
    model.eval()
    capture = cv2.VideoCapture(str(args.video))
    if not capture.isOpened():
        raise ValueError("Cannot decode video")
    fps = capture.get(cv2.CAP_PROP_FPS)
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid video FPS")
    poses, valid, times, pose_ms = [], [], [], []
    index, next_t = 0, 0.0
    began = time.perf_counter()
    with mp.solutions.pose.Pose(model_complexity=1, min_detection_confidence=0.5,
                                min_tracking_confidence=0.5) as detector:
        while capture.grab():
            timestamp = index / fps
            index += 1
            if timestamp + 1e-8 < next_t:
                continue
            next_t += 1 / 16
            ok, frame = capture.retrieve()
            if not ok:
                raise ValueError("Frame decode failed")
            if args.flip:
                frame = cv2.flip(frame, 1)
            t = time.perf_counter()
            result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            pose_ms.append((time.perf_counter() - t) * 1000)
            tracked = result.pose_landmarks is not None
            normalized = np.zeros(99, dtype=np.float32)
            if tracked:
                h, w = frame.shape[:2]
                joints = np.array([[p.x * w, p.y * h, p.z * w]
                                   for p in result.pose_landmarks.landmark], dtype=np.float32)
                span = np.ptp(joints, axis=0)
                tracked = bool((span > 1e-8).all())
                if tracked:
                    normalized = ((joints - joints.min(axis=0)) / span).reshape(99)
            assert np.isfinite(normalized).all()
            poses.append(normalized)
            valid.append(tracked)
            times.append(timestamp)
    capture.release()
    pose_elapsed = time.perf_counter() - began
    if not poses:
        raise ValueError("No video frames")
    x = torch.from_numpy(np.stack(poses))
    with torch.inference_mode():
        t = time.perf_counter()
        offline = model(x).sigmoid().numpy()
        offline_elapsed = time.perf_counter() - t
        half = len(x) // 2
        prefix = model(x[:half]).sigmoid().numpy()
        future_difference = float(np.abs(prefix - offline[:half]).max())
        t = time.perf_counter()
        online = np.concatenate([model(frame[None]).sigmoid().numpy() for frame in x])
        online_elapsed = time.perf_counter() - t
    assert offline.shape == online.shape == (len(x), len(labels))
    assert np.isfinite(offline).all() and np.isfinite(online).all()
    trigger = config["Action_trigger"]
    def assess(output):
        values = output[:, labels[args.exercise]]
        count, events = count_channel(values, valid, Action_trigger, trigger["enter_threshold"],
                                      trigger["exit_threshold"], trigger["momentum"])
        return {"count": count, "event_seconds": [times[i] for i in events],
                "saliency_min": float(values.min()), "saliency_max": float(values.max())}
    report = {
        "source_revision": revision, "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        "checkpoint_bytes": checkpoint.stat().st_size, "parameters": sum(p.numel() for p in model.parameters()),
        "video": str(args.video), "video_sha256": hashlib.sha256(args.video.read_bytes()).hexdigest(),
        "exercise_selected_in_advance": args.exercise, "used_ground_truth_count": False,
        "horizontal_flip": args.flip, "sample_fps": 16, "pose_frames": len(poses),
        "pose_detection_fraction": sum(valid) / len(valid), "pose_elapsed_seconds": pose_elapsed,
        "pose_ms_median": statistics.median(pose_ms), "pose_ms_p95": float(np.percentile(pose_ms, 95)),
        "whole_clip_inference_seconds": offline_elapsed, "single_frame_inference_seconds": online_elapsed,
        "past_prediction_change_when_future_appended": future_difference,
        "whole_clip": assess(offline), "single_frame": assess(online),
        "limits": "Explicit exercise channel; unreviewed counts; full-clip attention is not causal; no form assessment or Pi timing.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
