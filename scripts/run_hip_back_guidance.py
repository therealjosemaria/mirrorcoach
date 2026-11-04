"""Frozen Healthfx task runner: cached poses plus at most four new calls."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import time

from mirrorcoach.hip_back_guidance import SELECTED, measure, describe


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def scored(case, prediction):
    # Evaluation happens after prediction; these labels never enter perception.
    expected = {'H1': ('descent', 'hips_back_with_knee_bending', 'affirmative_teaching'),
                'H2': ('ascent', None, 'none'),
                'H3': ('motion_not_established', 'upright_visible', 'none'),
                'H4': ('unobservable', 'cannot_assess', 'cannot_assess')}[case]
    good = (prediction['phase'] == expected[0] and
            (expected[1] is None or prediction['relationship'] == expected[1]) and
            prediction['action'] == expected[2] and
            (case == 'H1' or prediction['cue'] is None) and
            prediction['correction_needed'] is None)
    return dict(case=case, prediction=prediction, passed=good)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', choices=['preflight', 'motion', 'controls'], required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    root = args.root
    plan = json.loads((root/'PLAN.json').read_text())
    private = repo/plan['private_directory']
    private.mkdir(parents=True, exist_ok=True)
    for name, expected in json.loads((root/'CODE_LOCK.json').read_text()).items():
        if sha(repo/name) != expected:
            raise ValueError('Locked code or plan changed')
    for name, expected in plan['semantic_freeze'].items():
        if sha(repo/name) != expected:
            raise ValueError('Parent task changed')
    def deadline():
        now = datetime.datetime.now(datetime.timezone.utc)
        if (now-datetime.datetime.fromisoformat(plan['started_at_utc'])).total_seconds() > plan['maximum_elapsed_seconds']:
            raise RuntimeError('Original effort/time cap reached')
    deadline()
    for info in plan['images'].values():
        if sha(repo/info['path']) != info['sha256']:
            raise ValueError('Frozen input changed')
    for info in plan['cached_poses'].values():
        if sha(repo/info['path']) != info['sha256']:
            raise ValueError('Cached pose changed')
    write(root/(args.stage+'-attempt.json'), dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                      MPLCONFIGDIR=str(private/'matplotlib-cache'))
    if args.stage != 'preflight' and not (root/'preflight.json').exists():
        raise ValueError('Constructor preflight required')
    if args.stage == 'controls':
        review = json.loads((root/'motion-review.json').read_text())
        if review.get('all_plausible') is not True:
            raise ValueError('Motion overlays require visual acceptance')
        if not all(r['passed'] for r in json.loads((root/'motion-results.json').read_text())):
            raise ValueError('Early behavior failed; controls not permitted')
    import mediapipe as mp
    import numpy as np
    from PIL import Image, ImageDraw
    if mp.__version__ != plan['mediapipe_version']:
        raise ValueError('Pose version changed; no installation')
    for name, expected in plan['assets'].items():
        if sha(Path(mp.__file__).parent/name) != expected:
            raise ValueError('Pose model changed; no download')
    config = plan['pose_configuration']
    if args.stage == 'preflight':
        with mp.solutions.pose.Pose(**config):
            pass
        write(root/'preflight.json', dict(initialized_and_closed=True, process_calls=0,
                                         mediapipe_version=mp.__version__, assets=plan['assets'], configuration=config))
        return

    def obtain(key):
        destination = private/(key+'.json')
        if destination.exists():
            return json.loads(destination.read_text())
        info = plan['images'][key]
        im = Image.open(repo/info['path']).convert('RGB')
        if list(im.size) != [384, 192]:
            raise ValueError('Native image dimensions changed')
        cached = plan['cached_poses'].get(key)
        if cached:
            record = json.loads((repo/cached['path']).read_text())
            if record['source']['sha256'] != info['sha256'] or record['image_size'] != list(im.size):
                raise ValueError('Cached input mismatch')
            points = record['points']; origin = 'exact_cached_pose'; elapsed = None
        else:
            deadline()
            if len(list(private.glob('*-process-attempt.json'))) >= plan['maximum_new_pose_calls']:
                raise RuntimeError('New pose-call cap reached')
            if (private/(key+'-process-attempt.json')).exists():
                raise FileExistsError('No inference retry')
            with mp.solutions.pose.Pose(**config) as detector:
                write(private/(key+'-process-attempt.json'), dict(image_sha256=info['sha256'], process_calls=1))
                started = time.monotonic()
                result = detector.process(np.asarray(im))
                elapsed = time.monotonic()-started
            points = None if result.pose_landmarks is None else [
                [float(p.x), float(p.y), float(p.z), float(p.visibility)]
                for p in result.pose_landmarks.landmark]
            origin = 'new_pose_call'
        record = dict(image_sha256=info['sha256'], image_size=list(im.size), points=points,
                      source_pts_seconds=info['source_pts_seconds'], origin=origin, detection_seconds=elapsed,
                      measurement=measure(points, im.size, plan['rules']))
        write(destination, record)
        overlay = im.resize((im.width*3, im.height*3))
        draw = ImageDraw.Draw(overlay)
        if points:
            for index, color in zip(SELECTED, ['yellow', 'cyan', 'green', 'orange', 'magenta']):
                x, y, _, visibility = points[index]
                if 0 <= x <= 1 and 0 <= y <= 1:
                    xx, yy = x*overlay.width, y*overlay.height
                    draw.ellipse((xx-4, yy-4, xx+4, yy+4), fill=color)
                    draw.text((xx+5, yy-10), f'{index} v={visibility:.2f}', fill=color, stroke_width=1, stroke_fill='black')
        overlay.save(private/(key+'-overlay.png'))
        return record

    if args.stage == 'motion':
        frames = {key: obtain(key) for key in ['full0', 'full1', 'full2', 'full3']}
        rows = [scored('H1', describe(frames['full0']['measurement'], frames['full1']['measurement'], plan['rules'])),
                scored('H2', describe(frames['full2']['measurement'], frames['full3']['measurement'], plan['rules']))]
    else:
        standing = obtain('full3')
        limited = [obtain(key) for key in ['torso0', 'torso1']]
        rows = [scored('H3', describe(standing['measurement'], None, plan['rules'])),
                scored('H4', describe(limited[0]['measurement'], limited[1]['measurement'], plan['rules']))]
    write(root/(args.stage+'-results.json'), rows)
    print(json.dumps(rows, indent=2))
    if not all(row['passed'] for row in rows):
        raise RuntimeError('Frozen case failed; stop, no retry or tuning')


if __name__ == '__main__':
    main()
