"""Make compact, aspect-preserving full-body research clips; no Pi connection."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time


def padded_roi(points, width, height, padding=0.15):
    """Pixel ROI containing every supplied point, with bounded context padding."""
    if width < 2 or height < 2 or not points or padding < 0:
        raise ValueError("Invalid frame, points or padding")
    if any(not math.isfinite(v) for point in points for v in point):
        raise ValueError("Nonfinite body coordinates")
    xs, ys = zip(*points)
    left, right = max(0, min(xs)), min(width, max(xs))
    top, bottom = max(0, min(ys)), min(height, max(ys))
    if right <= left or bottom <= top:
        raise ValueError("Degenerate body ROI")
    dx, dy = (right - left) * padding, (bottom - top) * padding
    x = max(0, math.floor((left - dx) / 2) * 2)
    y = max(0, math.floor((top - dy) / 2) * 2)
    r = min(width, math.ceil((right + dx) / 2) * 2)
    b = min(height, math.ceil((bottom + dy) / 2) * 2)
    return [x, y, r - x, b - y]


def probe(path):
    import cv2
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Cannot decode {path}")
    width, height = int(capture.get(3)), int(capture.get(4))
    fps = capture.get(cv2.CAP_PROP_FPS)
    frames, began = 0, time.perf_counter()
    while capture.grab():
        ok, _ = capture.retrieve()
        if not ok:
            raise ValueError("Decode failure")
        frames += 1
    elapsed = time.perf_counter() - began
    capture.release()
    if not frames or not math.isfinite(fps) or fps <= 0:
        raise ValueError("Empty video or invalid frame rate")
    return {"path": str(path), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "width": width, "height": height, "fps": fps, "frames": frames,
            "decode_seconds": elapsed, "decode_frames_per_second": frames / elapsed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    import cv2
    import mediapipe as mp
    source = probe(args.video)
    capture = cv2.VideoCapture(str(args.video))
    points, i, next_t, detected = [], 0, 0.0, 0
    # Offline union avoids crop jitter. It uses the full clip and is not an
    # online person-tracking implementation or a multi-person identity check.
    with mp.solutions.pose.Pose(model_complexity=1) as detector:
        while capture.grab():
            t = i / source["fps"]
            i += 1
            if t < next_t:
                continue
            next_t += 0.5
            ok, frame = capture.retrieve()
            if not ok:
                raise ValueError("ROI sample decode failed")
            result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if result.pose_landmarks:
                detected += 1
                points.extend((p.x * source["width"], p.y * source["height"])
                              for p in result.pose_landmarks.landmark)
    capture.release()
    width, height = source["width"], source["height"]
    roi = padded_roi(points, width, height) if points else [0, 0, width, height]
    x, y, w, h = roi
    filters = (f"crop={w}:{h}:{x}:{y},fps=16,"
               "scale=256:384:force_original_aspect_ratio=decrease:force_divisible_by=2,"
               "pad=256:384:(ow-iw)/2:(oh-ih)/2,setsar=1")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    formats = [("mp4", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-movflags", "+faststart"]),
               ("webm", ["-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-cpu-used", "4"])]
    for extension, codec in formats:
        output = args.output_dir / (args.video.stem + "-body-256x384." + extension)
        subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", str(args.video), "-an", "-vf", filters,
                        *codec, "-pix_fmt", "yuv420p", str(output)], check=True)
        entry = probe(output)
        assert (entry["width"], entry["height"], entry["fps"]) == (256, 384, 16.0)
        assert abs(entry["frames"] / 16 - source["frames"] / source["fps"]) < 0.15
        entry["size_reduction_fraction"] = 1 - entry["bytes"] / source["bytes"]
        outputs.append(entry)
    report = {"source": source, "roi_xywh": roi, "roi_samples_detected": detected,
              "roi_mode": "offline whole-clip joint union plus 15% padding; aspect ratio preserved with letterbox",
              "outputs": outputs,
              "limits": "Mac decode test only; no Pi timing, no form-accuracy claim; full-clip ROI needs a causal replacement for live use."}
    (args.output_dir / (args.video.stem + "-preparation.json")).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
