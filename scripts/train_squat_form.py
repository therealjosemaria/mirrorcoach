"""Exploratory squat form training on frozen MediaPipe pose features.

No text-generated labels, no pixel/background features, no safety claims.
The supplied image split has unknown subject independence and cannot validate
live coaching. A Good label also does not establish that an image is a squat.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time

LABELS = ['Good', 'Bad Back', 'Bad Heel']


def geometry_features(points, width, height):
    """33 xy/visibility joints -> 99 features, preserving pixel aspect ratio."""
    if len(points) != 33 or min(width, height) <= 0:
        raise ValueError('Expected 33 joints and valid dimensions')
    if any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError('Non-finite or malformed joints')
    xy = [(p[0] * width, p[1] * height) for p in points]
    center = [(xy[23][i] + xy[24][i]) / 2 for i in (0, 1)]
    shoulder = [(xy[11][i] + xy[12][i]) / 2 for i in (0, 1)]
    scale = math.dist(center, shoulder)
    if scale < 1e-6:
        raise ValueError('Degenerate torso')
    return [v for (x, y), p in zip(xy, points)
            for v in ((x - center[0]) / scale, (y - center[1]) / scale, p[2])]


def make_model(torch):
    return torch.nn.Sequential(torch.nn.Linear(99, 32), torch.nn.ReLU(),
                               torch.nn.Linear(32, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--epochs', type=int, default=150)
    args = parser.parse_args()
    if args.epochs < 1:
        raise ValueError('Epochs must be positive')
    import cv2
    import mediapipe as mp
    import numpy as np
    import torch
    torch.set_num_threads(4)
    torch.manual_seed(42)
    np.random.seed(42)
    records = json.loads((args.root / 'sample-manifest.json').read_text())['images']
    hashes = {split: {r['sha256'] for r in records if r['name'].startswith(split + '/')}
              for split in ['train', 'test']}
    if hashes['train'] & hashes['test']:
        raise ValueError('Exact duplicate across training/test split')
    rows, rejected = [], []
    began = time.perf_counter()
    with mp.solutions.pose.Pose(static_image_mode=True, model_complexity=1,
                                min_detection_confidence=.5) as pose:
        for record in records:
            path = args.root / 'images' / record['name']
            if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
                raise ValueError('Image hash changed')
            frame = cv2.imread(str(path))
            if frame is None:
                raise ValueError('Image decode failed')
            result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if result.pose_landmarks is None:
                rejected.append(record['name'])
                continue
            points = [[p.x, p.y, p.visibility] for p in result.pose_landmarks.landmark]
            name_parts = Path(record['name']).parts
            label = LABELS.index(name_parts[1].title())
            rows.append({'name': record['name'], 'label': label, 'split': name_parts[0],
                         'features': geometry_features(points, frame.shape[1], frame.shape[0])})
    extraction_seconds = time.perf_counter() - began
    data = {}
    for split in ['train', 'test']:
        selected = [r for r in rows if r['split'] == split]
        if set(r['label'] for r in selected) != {0, 1, 2}:
            raise ValueError('Every class must have detected poses in each split')
        data[split] = (torch.tensor([r['features'] for r in selected], dtype=torch.float32),
                       torch.tensor([r['label'] for r in selected]))
    x, y = data['train']
    mean, std = x.mean(0), x.std(0).clamp_min(.05)
    net = make_model(torch)
    optimizer = torch.optim.AdamW(net.parameters(), lr=.003, weight_decay=.01)
    losses = []
    began = time.perf_counter()
    for epoch in range(args.epochs):
        net.train()
        optimizer.zero_grad()
        loss = torch.nn.functional.cross_entropy(net((x - mean) / std), y)
        if not torch.isfinite(loss):
            raise ValueError('Non-finite training loss')
        losses.append(float(loss.detach()))
        loss.backward()
        optimizer.step()
    training_seconds = time.perf_counter() - began
    net.eval()
    metrics = {}
    with torch.inference_mode():
        for split, (features, target) in data.items():
            logits = net((features - mean) / std)
            predictions = logits.argmax(1)
            confusion = [[int(((target == i) & (predictions == j)).sum()) for j in range(3)] for i in range(3)]
            metrics[split] = {'n': len(target), 'accuracy': float((predictions == target).float().mean()),
                              'confusion_true_rows_predicted_columns': confusion}
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / 'squat-form-exploratory.pt'
    torch.save({'state_dict': net.state_dict(), 'mean': mean, 'std': std,
                'labels': LABELS, 'feature_version': 'hip_center_torso_scale_xy_visibility_v1'}, checkpoint)
    # Verify the saved artefact reproduces every prediction exactly.
    saved = torch.load(checkpoint, map_location='cpu', weights_only=True)
    restored = make_model(torch)
    restored.load_state_dict(saved['state_dict'], strict=True)
    restored.eval()
    with torch.inference_mode():
        assert torch.equal(net((x - mean) / std), restored((x - saved['mean']) / saved['std']))
    report = {'dataset_doi': '10.5281/zenodo.17558630', 'creator': 'Christopher Teng',
              'license': 'CC-BY-4.0', 'labels': LABELS, 'seed': 42, 'epochs': args.epochs,
              'pretrained_component': 'MediaPipe Pose full 0.10.21, frozen',
              'trained_component': 'Original 99-32-3 MLP form head; not fine-tuned PoseRAC',
              'parameters': sum(p.numel() for p in net.parameters()),
              'checkpoint_sha256': hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
              'checkpoint_bytes': checkpoint.stat().st_size, 'reload_predictions_identical': True,
              'pose_extraction_seconds': extraction_seconds, 'training_seconds': training_seconds,
              'initial_loss': losses[0], 'final_loss': losses[-1],
              'exact_train_test_duplicates': 0, 'metrics': metrics, 'rejected_images': rejected,
              'class_counts': dict(Counter(LABELS[r['label']] for r in rows)),
              'limits': ['Exploratory image labels, supplied split; subject/recording independence unknown.',
                         'No exercise recognition, rep-event labels, temporal training or mirror validation.',
                         'No live feedback release. Form labels and landmark correctness not independently verified.',
                         'Test split used for reporting only; fixed training duration, no test-driven tuning.']}
    (args.output / 'training-report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    (args.output / 'pose-features.json').write_text(json.dumps(rows, allow_nan=False))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
