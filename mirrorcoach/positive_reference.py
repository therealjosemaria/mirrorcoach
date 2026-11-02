"""Offline positive-example similarity, with no fault/safety/correctness classifier."""
from __future__ import annotations

import math
import copy
from collections import defaultdict

from .reference import KEYS, WEIGHTS, valid_feature_row

PHASES = ('descent',) * 5 + ('bottom_hold',) + ('ascent',) * 5
CONTEXT_KEYS = ('variation', 'loading', 'range_mode')


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def extract_cycle(rows, boundaries, *, generated_at, max_gap=.25):
    """Sample one complete generated cycle; full-cycle offline correspondence only."""
    keys = ('descent_start', 'bottom_reached', 'ascent_start', 'standing_reached')
    marks = [boundaries.get(k) for k in keys]
    if not all(_finite(t) and t >= 0 for t in marks):
        raise ValueError('Finite complete source-bounded phase endpoints required')
    start, bottom, ascent, end = marks
    if not start < bottom <= ascent < end:
        raise ValueError('Ordered complete cycle required')
    if not _finite(generated_at) or end > generated_at or generated_at - end > .75:
        raise ValueError('Stale or future cycle evidence')
    times = [r['seconds'] for r in rows]
    if not times or any(not _finite(t) for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Increasing finite feature timestamps required')
    if start < times[0] or end > times[-1]:
        raise ValueError('Cycle outside feature recording')
    # Inspect all rows in the interval, including those between sampled anchors.
    relevant = [r for r in rows if start <= r['seconds'] <= end]
    if not relevant or any(not valid_feature_row(r) for r in relevant):
        raise ValueError('Invalid/low-visibility cycle features')
    if any(b['seconds'] - a['seconds'] > max_gap for a, b in zip(relevant, relevant[1:])):
        raise ValueError('Feature gap inside cycle')

    def interpolate(t):
        for a, b in zip(rows, rows[1:]):
            if a['seconds'] <= t <= b['seconds']:
                if b['seconds'] - a['seconds'] > max_gap or not valid_feature_row(a) or not valid_feature_row(b):
                    raise ValueError('Unsupported interpolation interval')
                ratio = (t - a['seconds']) / (b['seconds'] - a['seconds'])
                pose = [a[k] + ratio * (b[k] - a[k]) for k in KEYS]
                visibility = min(a[k.replace('_degrees', '_visibility')] for k in KEYS)
                visibility = min(visibility, *(b[k.replace('_degrees', '_visibility')] for k in KEYS))
                return pose, visibility
        raise ValueError('Cannot interpolate endpoint')

    anchors = [start + (bottom - start) * i / 4 for i in range(5)]
    anchors += [(bottom + ascent) / 2]
    anchors += [ascent + (end - ascent) * i / 4 for i in range(5)]
    samples = [interpolate(t) for t in anchors]
    return {'poses': [p for p, _ in samples], 'anchor_visibility': [v for _, v in samples],
            'anchor_times_seconds': anchors, 'phase_names': list(PHASES),
            'durations_seconds': {'descent': bottom-start, 'bottom_hold': ascent-bottom,
                                  'ascent': end-ascent, 'total': end-start},
            'alignment_status': 'completed_cycle_offline_generated_phase_proposals_not_live_or_expert_labels'}


def _validate_sample(sample):
    poses = sample.get('poses', [])
    visibility = sample.get('anchor_visibility', [])
    if len(poses) != len(PHASES) or sample.get('phase_names') != list(PHASES):
        raise ValueError('Exactly eleven compatible phase anchors required')
    if len(visibility) != len(PHASES) or any(not _finite(v) or not .6 <= v <= 1 for v in visibility):
        raise ValueError('Unsupported anchor visibility')
    if any(len(p) != 4 or any(not _finite(v) or not 0 <= v <= 180 for v in p) for p in poses):
        raise ValueError('Finite compatible four-angle poses required')
    if any(not sample.get(k) for k in ('id', 'source_id', 'video_sha256', 'quality_provenance')):
        raise ValueError('Reference identity/quality provenance required')
    if sample.get('view_status') != 'reviewed_adequate_demo_view':
        raise ValueError('Unreviewed view is unsupported')
    if any(not sample.get('context', {}).get(k) for k in CONTEXT_KEYS):
        raise ValueError('Explicit variation/loading/range context required')


def _representation(sample, relative):
    top = sample['poses'][0]
    return [[top[i] - p[i] for i in range(4)] for p in sample['poses']] if relative else sample['poses']


def _distance(query, reference, *, relative, swap):
    a, b = _representation(query, relative), _representation(reference, relative)
    if swap:
        a = [[p[1], p[0], p[3], p[2]] for p in a]
    errors = [sum(w * (x-y)**2 for w, x, y in zip(WEIGHTS, p, q)) / sum(WEIGHTS)
              for p, q in zip(a, b)]
    per_phase = {phase: math.sqrt(sum(e for name, e in zip(PHASES, errors) if name == phase)
                               / PHASES.count(phase)) for phase in dict.fromkeys(PHASES)}
    return math.sqrt(sum(errors) / len(errors)), per_phase


class PositiveReferenceMemory:
    """Retain multiple positive modes; no mean-pose, Gaussian or decision cutoff."""
    def __init__(self, samples):
        if not samples or len({s['id'] for s in samples}) != len(samples):
            raise ValueError('Distinct positive example IDs required')
        for sample in samples:
            _validate_sample(sample)
            if sample.get('role') != 'accepted_reference_development':
                raise ValueError('Evaluation/style/unreviewed source cannot enter reference memory')
            if sample.get('rights_status') != 'permitted_local_reference_analysis':
                raise ValueError('Reference use rights unresolved')
        self.samples = copy.deepcopy(samples)

    def describe(self, query, *, relative=True, exclude_ids=()):
        try:
            _validate_sample(query)
        except (ValueError, KeyError, TypeError) as exc:
            return {'status': 'insufficient_features_or_context', 'reason': str(exc), 'comparisons': []}
        compatible = [s for s in self.samples if s['id'] not in exclude_ids and
                      all(s['context'][k] == query['context'][k] for k in CONTEXT_KEYS)]
        if not compatible:
            return {'status': 'unsupported_context_or_no_reference', 'comparisons': []}
        grouped = defaultdict(list)
        for ref in compatible:
            candidates = []
            for swap in (False, True):
                distance, phases = _distance(query, ref, relative=relative, swap=swap)
                candidates.append({'reference_id': ref['id'], 'reference_source_id': ref['source_id'],
                                   'distance_degrees': distance, 'phase_distances_degrees': phases,
                                   'orientation': 'left_right_swapped' if swap else 'direct'})
            grouped[ref['source_id']].append(min(candidates, key=lambda c: c['distance_degrees']))
        comparisons = []
        for source, candidates in sorted(grouped.items()):
            best = min(candidates, key=lambda c: c['distance_degrees'])
            comparisons.append(dict(best, source_example_count=len(candidates)))
        return {'status': 'positive_reference_similarity_only', 'comparisons': comparisons,
                'nearest': min(comparisons, key=lambda c: c['distance_degrees']),
                'representation': 'standing_start_relative' if relative else 'raw_angles',
                'timing': query.get('durations_seconds'),
                'limits': 'Descriptive similarity, not correctness/safety or a Gaussian probability. '
                          'Camera/proportion confounds remain; all phase anchors are offline estimates. '
                          'Nearest examples are not independent population density or corrective instructions.'}
