"""Offline evaluation of Qualcomm's frozen fitness encoder; not a form validator.

Research dependencies live in a separate environment. Upstream source and model
assets stay outside Git. No training or network access occurs in this runner.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

UPSTREAM_REVISION = "a573ee0b98938b81c1b3e19f94c5fab5d1856f26"


def checkpoint_key(key):
    if key.startswith("0.cnn."):
        return "module.features." + key.removeprefix("0.cnn.")
    if key.startswith("2.1."):
        return "module.classifier.1." + key.removeprefix("2.1.")
    raise ValueError(f"Unknown inference parameter: {key}")


def map_checkpoint(expected, checkpoint):
    """Rename known prefixes only, with complete shape/key coverage."""
    converted, used = {}, set()
    for key, tensor in expected.items():
        original = checkpoint_key(key)
        if original not in checkpoint or checkpoint[original].shape != tensor.shape:
            raise ValueError(f"Missing or mismatched pretrained tensor: {original}")
        converted[key] = checkpoint[original]
        used.add(original)
    ignored = sorted(set(checkpoint) - used)
    allowed = ("module.detector_1.", "module.detector_2.", "module.cnn_detector_bloc.", "module.upsampler.")
    if any(not key.startswith(allowed) for key in ignored):
        raise ValueError("Unexpected unused checkpoint parameters")
    return converted, ignored


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_video(model, video, labels, flip, sample_fps=16, max_seconds=None, start_seconds=0):
    import cv2
    import numpy as np
    import torch

    model.net.eval()  # Upstream temporal layers reset their internal state here.
    model.reset_buffer()
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ValueError(f"Cannot decode {video}")
    fps = capture.get(cv2.CAP_PROP_FPS)
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("Video needs a finite positive frame rate")
    outputs, timings, times = [], [], []
    frame_index, sampled, next_time = 0, 0, start_seconds
    began = time.perf_counter()
    try:
        with torch.inference_mode():
            while capture.grab():
                timestamp = frame_index / fps
                frame_index += 1
                if max_seconds is not None and timestamp >= start_seconds + max_seconds:
                    break
                if timestamp + 1e-8 < next_time:
                    continue
                next_time += 1 / sample_fps
                ok, frame = capture.retrieve()
                if not ok:
                    raise ValueError("Video decode failed")
                if flip:
                    frame = cv2.flip(frame, 1)
                if sampled == 0:
                    # Same 12-frame initial padding as the official extractor.
                    for _ in range(12):
                        model(frame)
                started = time.perf_counter()
                logits = model(frame)
                timings.append(time.perf_counter() - started)
                sampled += 1
                if logits is not None:
                    scores = torch.from_numpy(logits).sigmoid().numpy().reshape(-1, len(labels))
                    if not np.isfinite(scores).all():
                        raise ValueError("Nonfinite model output")
                    outputs.append(scores[-1])
                    times.append(timestamp)
    finally:
        capture.release()
    elapsed = time.perf_counter() - began
    if not outputs:
        raise ValueError("No model predictions")
    scores = np.stack(outputs)
    means = scores.mean(axis=0)
    ids = np.argsort(means)[-10:][::-1]
    top = [{"label": labels[i], "mean_sigmoid_score": float(means[i])} for i in ids]
    # Group variants by their literal label prefix; these are not probabilities.
    families = sorted(set(label.split(" - ")[0] for label in labels))
    grouped = []
    for family in families:
        indices = [i for i, label in enumerate(labels) if label.split(" - ")[0] == family]
        grouped.append({"label_family": family, "mean_max_variant_score": float(scores[:, indices].max(axis=1).mean())})
    grouped.sort(key=lambda row: row["mean_max_variant_score"], reverse=True)
    return {
        "video": str(video), "video_sha256": sha256(video), "horizontal_flip": flip,
        "sample_fps": sample_fps, "sampled_frames": sampled, "prediction_steps": len(outputs),
        "start_seconds": start_seconds,
        "processed_video_seconds": frame_index / fps - start_seconds, "elapsed_seconds": elapsed,
        "sampled_frames_per_wall_second": sampled / elapsed,
        "frame_call_ms_median": statistics.median(timings) * 1000,
        "frame_call_ms_p95": float(np.percentile(timings, 95)) * 1000,
        "top_mean_labels": top, "top_label_families": grouped[:10],
        "top_squat_labels": [{"label": labels[i], "mean_sigmoid_score": float(means[i]),
                              "peak_sigmoid_score": float(scores[:, i].max())}
                             for i in sorted((i for i, label in enumerate(labels) if "squat" in label.lower()),
                                             key=lambda i: means[i], reverse=True)[:5]],
        "timeline": [{"seconds": t, "top_label": labels[int(row.argmax())],
                      "sigmoid_score": float(row.max())} for t, row in zip(times, scores)],
        "limits": "Uncalibrated scores; no expert form labels, rep counts or Pi/audio latency measurement.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--video", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-seconds", type=float)
    parser.add_argument("--start-seconds", type=float, default=0)
    parser.add_argument("--compare-flip", action="store_true")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if not (0 <= args.start_seconds < float("inf")) or (
        args.max_seconds is not None and not (0 < args.max_seconds < float("inf"))
    ):
        raise ValueError("Invalid video interval")
    revision = subprocess.check_output(["git", "-C", str(args.source), "rev-parse", "HEAD"], text=True).strip()
    if revision != UPSTREAM_REVISION:
        raise ValueError("Upstream revision differs from the audited source")
    import torch
    torch.set_num_threads(args.threads)
    sys.path.insert(0, str(args.source.resolve()))
    from src.vision_modules.vision_model import Hypermodel
    label_path = args.model_dir / "efficientnet4Lite_1.8.3_label2int.json"
    mapping = json.loads(label_path.read_text())["global"]
    if set(mapping.values()) != set(range(len(mapping))):
        raise ValueError("Label IDs must be complete and unique")
    labels = [None] * len(mapping)
    for label, index in mapping.items():
        labels[index] = label
    weight_path = args.model_dir / "efficientnet4Lite_1.8.3.checkpoint"
    original = torch.load(weight_path, map_location="cpu", weights_only=True)
    model = Hypermodel(num_global_classes=len(labels), gpus=None, path_weights=None)
    model.initialize()
    converted, ignored = map_checkpoint(model.net.state_dict(), original)
    model.net.load_state_dict(converted, strict=True)
    assert all(torch.equal(model.net.state_dict()[key], value) for key, value in converted.items())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    export_path = args.output.parent / "fitcoach-classifier-only.pt"
    torch.save(converted, export_path)
    report = {
        "model": "FitCoach fitness encoder/classifier; frozen weights", "source_revision": revision,
        "checkpoint_sha256": sha256(weight_path), "label_sha256": sha256(label_path),
        "original_checkpoint_bytes": weight_path.stat().st_size, "inference_checkpoint_bytes": export_path.stat().st_size,
        "inference_checkpoint_sha256": sha256(export_path), "loaded_tensors": len(converted),
        "excluded_detector_tensors": ignored, "parameter_count": sum(p.numel() for p in model.net.parameters()),
        "class_count": len(labels), "curl_labels": [label for label in labels if "curl" in label.lower()],
        "torch": torch.__version__, "host": platform.platform(), "device": "cpu", "threads": args.threads,
        "results": [],
    }
    for video in args.video:
        for flip in ([False, True] if args.compare_flip else [False]):
            result = run_video(model, video, labels, flip, max_seconds=args.max_seconds,
                               start_seconds=args.start_seconds)
            report["results"].append(result)
            args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
            print(video.name, "flip=" + str(flip), result["top_label_families"][:3], flush=True)


if __name__ == "__main__":
    main()
