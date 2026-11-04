"""Washington-only bounded transfer wrapper; original coaching code is unchanged."""
import argparse
import datetime
import json
import os
from pathlib import Path

from mirrorcoach.hip_back_guidance import SELECTED, measure, describe
from scripts.run_hip_back_guidance import sha, write, scored


def preserve_healthfx(repo, plan):
    old = repo/'benchmarks/training-runs/2026-11-04/hip-back-guidance-v1'
    evidence = json.loads((old/'POSE_EVIDENCE.json').read_text())
    measurements = {}
    for key, item in evidence.items():
        path = repo/item['complete_raw_record_path']
        if sha(path) != item['complete_raw_record_sha256']:
            raise ValueError('Protected raw pose changed')
        raw = json.loads(path.read_text())
        measurements[key] = measure(raw['points'], raw['image_size'], plan['rules'])
    pairs = [('full0', 'full1'), ('full2', 'full3'), ('full3', None), ('torso0', 'torso1')]
    predictions = [describe(measurements[a], measurements[b] if b else None, plan['rules'],
                            facing=plan['facing'].removesuffix('_source_fixed'),
                            guided_practice=plan['guided_practice']) for a, b in pairs]
    saved = json.loads((old/'motion-results.json').read_text()) + json.loads((old/'controls-results.json').read_text())
    rows = [dict(case=row['case'], identical=prediction == row['prediction'],
                 prediction=prediction) for row, prediction in zip(saved, predictions)]
    if len(saved) != 4 or not all(r['identical'] for r in rows):
        raise ValueError('Exact protected case regression')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', choices=['preflight', 'upright', 'descent', 'ascent'], required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    root = args.root
    plan = json.loads((root/'PLAN.json').read_text())
    for name, expected in {**plan['protected_files'], **json.loads((root/'CODE_LOCK.json').read_text())}.items():
        if sha(repo/name) != expected:
            raise ValueError('Frozen implementation, task or protected file changed')
    def deadline():
        if (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(plan['started_at_utc'])).total_seconds() > plan['maximum_elapsed_seconds']:
            raise RuntimeError('Original 30-minute budget exhausted')
    deadline()
    for info in plan['images'].values():
        if sha(repo/info['path']) != info['sha256']:
            raise ValueError('Frozen source image changed')
    private = repo/plan['private_directory']
    private.mkdir(parents=True, exist_ok=True)
    if args.stage != 'preflight' and not (root/'preflight.json').exists():
        raise ValueError('Constructor preflight required')
    previous = {'descent': 'upright', 'ascent': 'descent'}.get(args.stage)
    if previous:
        if not json.loads((root/(previous+'-result.json')).read_text())['passed']:
            raise RuntimeError('Previous case failed')
        if json.loads((root/(previous+'-review.json')).read_text()).get('plausible') is not True:
            raise ValueError('Previous overlay needs visual acceptance')
    write(root/(args.stage+'-attempt.json'), dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                      MPLCONFIGDIR=str(repo/'benchmarks/private/hip-back-guidance-v1/matplotlib-cache'))
    import mediapipe as mp
    import numpy as np
    from PIL import Image, ImageDraw
    if mp.__version__ != plan['mediapipe_version']:
        raise ValueError('Runtime changed; no installation')
    for name, expected in plan['assets'].items():
        if sha(Path(mp.__file__).parent/name) != expected:
            raise ValueError('Model changed; no download')
    if args.stage == 'preflight':
        retained = preserve_healthfx(repo, plan)
        with mp.solutions.pose.Pose(**plan['pose_configuration']):
            pass
        write(root/'preflight.json', dict(initialized_and_closed=True, process_calls=0,
                                         protected_healthfx_cases=retained, assets=plan['assets'],
                                         mediapipe_version=mp.__version__, configuration=plan['pose_configuration']))
        return

    def obtain(key):
        path = private/(key+'.json')
        if path.exists():
            return json.loads(path.read_text())
        info = plan['images'][key]
        im = Image.open(repo/info['path']).convert('RGB')
        if list(im.size) != plan['native_image_size']:
            raise ValueError('Native dimensions changed')
        deadline()
        if len(list(private.glob('*-process-attempt.json'))) >= plan['maximum_new_pose_calls']:
            raise RuntimeError('Pose-call cap reached')
        attempt = private/(key+'-process-attempt.json')
        if attempt.exists():
            raise FileExistsError('No repeated image call')
        with mp.solutions.pose.Pose(**plan['pose_configuration']) as detector:
            write(attempt, dict(image_sha256=info['sha256'], process_calls=1))
            output = detector.process(np.asarray(im))
        points = None if output.pose_landmarks is None else [
            [float(p.x), float(p.y), float(p.z), float(p.visibility)] for p in output.pose_landmarks.landmark]
        record = dict(image_sha256=info['sha256'], source_pts_seconds=info['source_pts_seconds'],
                      image_size=list(im.size), points=points, measurement=measure(points, im.size, plan['rules']))
        write(path, record)
        overlay = im.resize((im.width*2, im.height*2))  # Display only; model input stays native.
        draw = ImageDraw.Draw(overlay)
        if points:
            for index, color in zip(SELECTED, ['yellow', 'cyan', 'green', 'orange', 'magenta']):
                x, y, _, visibility = points[index]
                if 0 <= x <= 1 and 0 <= y <= 1:
                    xx, yy = x*overlay.width, y*overlay.height
                    draw.ellipse((xx-4, yy-4, xx+4, yy+4), fill=color)
                    draw.text((xx+5, yy-10), f'{index} v={visibility:.2f}', fill=color,
                              stroke_width=1, stroke_fill='black')
        overlay.save(private/(key+'-overlay.png'))
        return record

    case_id = {'upright': 'W3', 'descent': 'W1', 'ascent': 'W2'}[args.stage]
    case = next(c for c in plan['cases'] if c['id'] == case_id)
    values = [obtain(key)['measurement'] for key in case['inputs']]
    prediction = describe(values[0], values[1] if len(values) == 2 else None, plan['rules'],
                          facing=plan['facing'].removesuffix('_source_fixed'), guided_practice=plan['guided_practice'])
    historical_id = {'W1': 'H1', 'W2': 'H2', 'W3': 'H3'}[case_id]
    row = scored(historical_id, prediction)
    row['case'] = case_id
    write(root/(args.stage+'-result.json'), row)
    print(json.dumps(row, indent=2))
    if not row['passed']:
        raise RuntimeError('Frozen transfer case failed; stop without retry or tuning')


if __name__ == '__main__':
    main()
