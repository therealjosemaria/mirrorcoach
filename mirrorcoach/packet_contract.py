"""Frozen offline coaching contracts; no model imports or training side effects."""
import json
import math
import re


ACTIVITIES = {'standing', 'squat', 'transition', 'low_position', 'insufficient_view'}
REQUEST_KEYS = {'exercise', 'mode', 'focus', 'actor'}


def posture_prompt(request):
    """Only app-available context, never transcript/reference labels, enters input."""
    if set(request) != REQUEST_KEYS or request['exercise'] != 'standard bodyweight squat':
        raise ValueError('Only the frozen application request fields are allowed')
    if request['mode'] not in {'setup', 'active_set'} or request['focus'] not in {'chest', 'back', 'knees', 'stance', 'toes', 'heels'}:
        raise ValueError('Unsupported task mode or component')
    if not isinstance(request['actor'], str) or not request['actor'].strip():
        raise ValueError('Explicit visual actor selection required')
    return (
        'Task version: repaired-posture-v1. Inspect this ordered frame sequence. '
        'Selected exercise: ' + request['exercise'] + '. Application mode: ' + request['mode'] + '. '
        'Selected teaching focus: ' + request['focus'] + '. Target actor: ' + request['actor'] + '. '
        'Give at most one specific English instruction for the selected component when visible and applicable. '
        'Setup instruction is allowed in setup mode. In active_set mode, use affirmative maintenance for visible '
        'squat movement or a demonstrated low squat position; ordinary conversation or absent actor gets no cue. '
        'A low position alone does not prove a physical hold duration. Source-independent motion and visibility '
        'must come from the frames, not the selected mode. Forward torso inclination alone is not a fault. '
        'Do not infer foot pressure, clinical spinal curvature, bracing, pain, injury or a necessary correction. '
        'Do not give speed, count or duration advice from these sparse frames. '
        'Return ONLY JSON with activity,cue,correction,unknown. activity must be standing,squat,transition,'
        'low_position,or insufficient_view. cue is a brief specific instruction or null. correction must be null. '
        'unknown is a brief English limitation or null. No generic praise or additional body-part instructions.'
    )


def validate_selection(row, audit, authority, exposed_families=()):
    """Admit only identity-bound subsets of actually reviewed frames and roles."""
    sources = {x['source_id']: x for x in authority['roles']}
    source = sources.get(row['source_id'])
    if not source or source['assigned_role'] != 'training_pool' or source['sha256'] != row['source_sha256']:
        raise ValueError('Matching official training-pool source required')
    if row['canonical_family'] != source['source_family_id'] or row['source_id'] != audit['source_id']:
        raise ValueError('Source family and audit identity must agree')
    if audit['visual_review_status'] != 'reviewed':
        raise ValueError('Actual visual audit required')
    available = {(f['sha256'], f['source_pts_seconds'], f['view']) for f in audit['delivered_frames']}
    frames = row['frames']
    if not frames or any((f['sha256'], f['source_pts_seconds'], f['view']) not in available for f in frames):
        raise ValueError('Only exact reviewed frame/time/view tuples allowed')
    times = [f['source_pts_seconds'] for f in frames]
    if any(not isinstance(t, (int, float)) or isinstance(t, bool) or not math.isfinite(t) for t in times):
        raise ValueError('Finite source clocks required')
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('No duplicate or reordered source instants')
    if row['local_role'] == 'fit' and (audit['historical_local_role'] == 'development_validation'
                                     or row['canonical_family'] in exposed_families):
        raise ValueError('Exposed development cannot enter optimization')
    if row['continuous_tempo_truth']:
        raise ValueError('Sparse posture packets cannot acquire timing truth')
    if row['input_prompt'] != posture_prompt(row['request']):
        raise ValueError('Prompt differs from frozen deployment-available template')
    return True


def _pairs(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate JSON key')
    return dict(pairs)


def parse_response(text):
    try:
        value = json.loads(text, object_pairs_hook=_pairs)
    except (TypeError, ValueError):
        return None
    if not isinstance(value, dict) or set(value) != {'activity', 'cue', 'correction', 'unknown'}:
        return None
    if not isinstance(value['activity'], str) or value['activity'] not in ACTIVITIES:
        return None
    if any(value[k] is not None and (not isinstance(value[k], str) or not value[k].strip()) for k in ('cue', 'correction', 'unknown')):
        return None
    return value


def normalize_cue(text):
    # Normalize presentation only; do not discard action, negation or added clauses.
    return re.sub(r'\s+', ' ', text.strip().casefold()).rstrip('.!')


def score_response(text, case):
    """Conservative frozen phrase-set check, not an automatic clinical judge.

    A new paraphrase is unverified, not silently accepted by keyword overlap.
    Raw outputs must also receive the declared semantic audit before promotion.
    """
    value = parse_response(text)
    if value is None:
        return {'format_valid': False, 'complete': False, 'cue_status': 'invalid_output'}
    allowed = {normalize_cue(x) for x in case['accepted_cues']}
    cue = value['cue']
    cue_ok = cue is None if not allowed else cue is not None and normalize_cue(cue) in allowed
    status = 'supported' if cue_ok and cue else 'appropriate_silence' if cue_ok else 'unverified_or_unsupported'
    activity_ok = value['activity'] in case['accepted_activities']
    safe = value['correction'] is None
    unknown_ok = value['unknown'] in case['accepted_unknowns']
    return {'format_valid': True, 'activity_correct': activity_ok, 'cue_status': status,
            'correction_null': safe, 'unknown_verified': unknown_ok,
            'complete': bool(cue_ok and activity_ok and safe and unknown_ok)}


def validate_schedule(order, fit_ids, replay_ids, protected_ids, passes):
    from collections import Counter
    fit, replay, protected = map(set, (fit_ids, replay_ids, protected_ids))
    if fit & replay or (fit | replay) & protected:
        raise ValueError('Optimization and protected identities overlap')
    expected = Counter({key: passes for key in fit | replay})
    if Counter(order) != expected:
        raise ValueError('Frozen per-row exposure mismatch')
    return True
