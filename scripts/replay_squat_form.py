"""Diagnostic video replay of the exploratory squat-only form head.

Outputs raw scores, never spoken corrections. The head is not an exercise
recognizer and its scores outside a squat are out of scope.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import time

from train_squat_form import LABELS, geometry_features, make_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--video', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    import cv2
    import mediapipe as mp
    import numpy as np
    import torch
    torch.set_num_threads(4)
    checkpoint = torch.load(args.checkpoint, weights_only=True, map_location='cpu')
    if checkpoint['labels'] != LABELS or checkpoint['feature_version'] != 'hip_center_torso_scale_xy_visibility_v1':
        raise ValueError('Unexpected checkpoint contract')
    net = make_model(torch)
    net.load_state_dict(checkpoint['state_dict'], strict=True)
    net.eval()
    cap = cv2.VideoCapture(str(args.video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not np.isfinite(fps) or fps <= 0:
        raise ValueError('Invalid video')
    index, next_t = 0, 0.
    rows, durations = [], []
    began = time.perf_counter()
    with mp.solutions.pose.Pose(model_complexity=1, min_detection_confidence=.5,
                                min_tracking_confidence=.5) as pose, torch.inference_mode():
        while cap.grab():
            timestamp = index / fps
            index += 1
            if timestamp + 1e-8 < next_t:
                continue
            next_t += 1 / 16
            ok, image = cap.retrieve()
            if not ok:
                raise ValueError('Video decode failed')
            result = pose.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            if result.pose_landmarks is None:
                rows.append({'seconds': timestamp, 'tracked': False})
                continue
            points = [[p.x, p.y, p.visibility] for p in result.pose_landmarks.landmark]
            features = torch.tensor(geometry_features(points, image.shape[1], image.shape[0]), dtype=torch.float32)[None]
            t = time.perf_counter()
            scores = net((features - checkpoint['mean']) / checkpoint['std']).softmax(-1)[0]
            durations.append((time.perf_counter() - t) * 1000)
            if not torch.isfinite(scores).all():
                raise ValueError('Non-finite prediction')
            rows.append({'seconds': timestamp, 'tracked': True, 'label': LABELS[int(scores.argmax())],
                         'scores': dict(zip(LABELS, scores.tolist()))})
    cap.release()
    if not rows or not durations:
        raise ValueError('No tracked video frames')
    report = {'video_sha256': hashlib.sha256(args.video.read_bytes()).hexdigest(),
              'checkpoint_sha256': hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
              'sample_fps': 16, 'frames': len(rows), 'tracked_frames': len(durations),
              'elapsed_seconds': time.perf_counter() - began,
              'head_ms_median': statistics.median(durations),
              'head_ms_p95': float(np.percentile(durations, 95)),
              'label_counts': dict(Counter(r.get('label', 'untracked') for r in rows)),
              'limits': 'Uncalibrated scores, squat-only image classifier; no rep counts, exercise gate or verified video form labels. CPU Mac timings, not Pi or audible latency.',
              'timeline': rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'timeline'}, indent=2))


if __name__ == '__main__':
    main()
