"""Audit accepted-pose reference distances; no form verdict or tempo diagnosis."""
import argparse
import hashlib
import json
import math
from pathlib import Path


JOINTS = (11, 12, 23, 24, 25, 26, 27, 28)
WEIGHTS = (1, 1, 2, 2, 2, 2, 2, 2)
MIN_VISIBILITY = .6


def normalize_pose(points, width, height):
    """Keep camera orientation; normalize translation and uniform image scale."""
    if len(points) != 33 or min(width, height) <= 0:
        raise ValueError('33 points and positive dimensions required')
    if any(len(p) != 4 or not all(math.isfinite(float(x)) for x in p) for p in points):
        raise ValueError('Finite xy/z/visibility required')
    if any(points[i][3] < MIN_VISIBILITY or not all(0 <= points[i][j] <= 1 for j in (0, 1)) for i in JOINTS):
        return None
    xy = [(float(points[i][0])*width, float(points[i][1])*height) for i in JOINTS]
    hip = tuple((xy[2][j]+xy[3][j])/2 for j in (0, 1))
    shoulder = tuple((xy[0][j]+xy[1][j])/2 for j in (0, 1))
    scale = math.dist(hip, shoulder)
    if scale < 1e-8:
        return None
    return tuple(((x-hip[0])/scale, (y-hip[1])/scale) for x, y in xy)


def pose_distance(a, b):
    if len(a) != len(JOINTS) or len(b) != len(JOINTS):
        raise ValueError('Matching normalized pose dimensions required')
    return math.sqrt(sum(w*sum((x-y)**2 for x, y in zip(p, q))
                         for w, p, q in zip(WEIGHTS, a, b))/sum(WEIGHTS))


def playback_span(times):
    if not len(times) or any(not math.isfinite(float(t)) for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Finite increasing timestamps required')
    return float(times[-1]-times[0])


def eligible_indices(times, query_time, exclusion_seconds):
    if exclusion_seconds < 0 or not math.isfinite(exclusion_seconds) or not math.isfinite(query_time):
        raise ValueError('Finite query time and nonnegative exclusion required')
    return [i for i, t in enumerate(times) if abs(t-query_time) > exclusion_seconds]


def nearest_distances(reference, query, reference_times=None, query_times=None, exclusion_seconds=1.):
    import numpy as np
    if not reference or not query:
        raise ValueError('Usable reference and query poses required')
    r = np.asarray(reference, dtype=float)
    weights = np.asarray(WEIGHTS, dtype=float)
    distances = []
    if (reference_times is None) != (query_times is None):
        raise ValueError('Both time arrays required for temporal exclusion')
    if reference_times is not None and (len(reference_times) != len(reference) or len(query_times) != len(query)):
        raise ValueError('Pose/time dimensions must match')
    for i, pose in enumerate(query):
        candidates = r
        if reference_times is not None:
            eligible = eligible_indices(reference_times, query_times[i], exclusion_seconds)
            if not eligible:
                raise ValueError('No reference outside temporal exclusion')
            candidates = r[eligible]
        distances.append(float(np.sqrt((((candidates-pose)**2).sum(axis=2)*weights).sum(axis=1)/weights.sum()).min()))
    return {'query_frames': len(distances), 'median': float(np.median(distances)),
            'p95': float(np.quantile(distances, .95)), 'maximum': max(distances)}


def load_cache(directory, video):
    import numpy as np
    directory = Path(directory)
    metadata = json.loads((directory/'pose-cache-metadata.json').read_text())
    cache = directory/'pose-cache.npz'
    if hashlib.sha256(Path(video).read_bytes()).hexdigest() != metadata['video_sha256']:
        raise ValueError('Video hash mismatch')
    if hashlib.sha256(cache.read_bytes()).hexdigest() != metadata['cache_sha256']:
        raise ValueError('Pose cache hash mismatch')
    with np.load(cache, allow_pickle=False) as data:
        times, points = data['seconds'], data['landmarks']
    if points.shape != (len(times), 33, 4) or not len(times) or not np.isfinite(times).all() or np.any(np.diff(times) <= 0):
        raise ValueError('Invalid cache or timestamps')
    normalized = [normalize_pose(p.tolist(), metadata['width'], metadata['height']) for p in points]
    return metadata, times, points, normalized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-cache', type=Path, required=True)
    parser.add_argument('--reference-video', type=Path, required=True)
    parser.add_argument('--query-cache', type=Path, required=True)
    parser.add_argument('--query-video', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rm, rt, rp, reference = load_cache(args.reference_cache, args.reference_video)
    qm, qt, qp, query = load_cache(args.query_cache, args.query_video)
    controls = []
    raw_errors = []
    for points, original in zip(rp, reference):
        if original is None:
            continue
        transformed = points.copy()
        transformed[:, 0] = .7*points[:, 0]+.1
        transformed[:, 1] = .7*points[:, 1]+.1
        normalized = normalize_pose(transformed.tolist(), rm['width'], rm['height'])
        if normalized is None:
            raise ValueError('Framing control unexpectedly lost visibility')
        controls.append(pose_distance(original, normalized))
        raw_errors.append(math.sqrt(sum(
            ((float(points[i][0])-float(transformed[i][0]))*rm['width'])**2 +
            ((float(points[i][1])-float(transformed[i][1]))*rm['height'])**2
            for i in JOINTS)/len(JOINTS)))
    if not controls:
        raise ValueError('No valid reference frames')
    valid_r = [p for p in reference if p is not None]
    valid_q = [p for p in query if p is not None]
    valid_rt = [float(t) for t,p in zip(rt,reference) if p is not None]
    valid_qt = [float(t) for t,p in zip(qt,query) if p is not None]
    if rm['extractor'] != qm['extractor']:
        raise ValueError('Different pose extractor contracts cannot be silently compared')
    report = {
        'configuration': {'joints': JOINTS, 'weights': WEIGHTS, 'minimum_visibility': MIN_VISIBILITY,
                          'normalization': 'hip-center, torso-scale, pixel aspect correct; no rotation'},
        'reference_video_sha256': rm['video_sha256'], 'query_video_sha256': qm['video_sha256'],
        'extractor_contracts': {'reference': rm['extractor'], 'query': qm['extractor']},
        'cache_sha256': {'reference': rm['cache_sha256'], 'query': qm['cache_sha256']},
        'coverage': {'reference': [len(valid_r), len(reference)], 'query': [len(valid_q), len(query)]},
        'framing_control': {'maximum_normalized_error': max(controls),
                            'maximum_raw_pixel_error': max(raw_errors), 'gate': max(controls) <= 1e-6},
        'query_to_reference': nearest_distances(valid_r, valid_q),
        'reference_to_query': nearest_distances(valid_q, valid_r),
        'within_recording_excluding_plus_minus_one_second': {
            'reference': nearest_distances(valid_r,valid_r,valid_rt,valid_rt),
            'query': nearest_distances(valid_q,valid_q,valid_qt,valid_qt),
            'limits': 'Correlated same-person development diagnostic, not independent validation or threshold calibration'},
        'playback_time_span_seconds': {'reference': playback_span(rt), 'query': playback_span(qt)},
        'limits': 'Static nearest-reference geometry only. Different views, people and squat variations confound cross-clip distances. No phase labels, correctness thresholds, coaching cues, training or independent accuracy claim. Playback span is not rep tempo.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
