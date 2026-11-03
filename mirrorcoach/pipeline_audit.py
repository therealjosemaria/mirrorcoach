"""Evidence checks for instruction packets; never automatic visual/form labels."""
import math


def verify_source(unit, authority):
    rows = {r['source_id']: r for r in authority['roles']}
    row = rows.get(unit['source_id'])
    if not row or row['assigned_role'] != 'training_pool' or row['sha256'] != unit['source_sha256']:
        raise ValueError('Source must match authoritative training-pool identity')
    return row


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def audit_unit(unit, authority):
    source = verify_source(unit, authority)
    window = unit['visual_window_source_seconds']
    if len(window) != 2 or not all(finite(x) for x in window) or not 0 <= window[0] < window[1]:
        raise ValueError('Finite ordered visual source interval required')
    instruction = unit.get('source_instruction', {})
    speech = instruction.get('native_utterance_windows', unit.get('original_instruction_windows', []))
    if any(not all(finite(s.get(k)) for k in ('start', 'end')) or not 0 <= s['start'] < s['end'] for s in speech):
        raise ValueError('Native instruction spans must retain ordered source clocks')
    streams = unit.get('control_streams')
    frames = streams[0]['frames'] if streams else unit['training_input']['frames']
    times = [f['source_pts_seconds'] for f in frames]
    if not times or not all(finite(t) for t in times) or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Distinct ordered native selected-frame clocks required')
    if any(t < window[0] - .002 or t > window[1] + .002 for t in times):
        raise ValueError('Frames outside reviewed visual interval')
    overlap = any(max(s['start'], window[0]) < min(s['end'], window[1]) for s in speech)
    gap = min((window[0] - s['end'] for s in speech if s['end'] <= window[0]), default=None)
    cue = unit['target']['cue']
    issues = []
    if cue is not None and not speech:
        issues.append('missing_native_instruction_anchor')
    if cue is not None and speech and not overlap:
        issues.append('noncontemporaneous_instruction_requires_explicit_alignment')
    if unit.get('pilot_role') == 'development_validation':
        issues.append('historical_local_development_not_fresh_test')
    return {'unit_id': unit['unit_id'], 'source_id': unit['source_id'], 'source_sha256': unit['source_sha256'],
            'canonical_family': source['source_family_id'], 'official_role': 'training_pool',
            'historical_local_role': unit.get('pilot_role', 'prepared_only'),
            'visual_source_seconds': window, 'native_instruction_windows': speech,
            'native_instruction_overlaps_visual': overlap, 'prior_instruction_gap_seconds': gap,
            'selected_source_times': times, 'unique_instants': len(times),
            'duplicated_full_body_stream': bool(streams and len(streams) == 2 and
                [f['sha256'] for f in streams[0]['frames']] == [f['sha256'] for f in streams[1]['frames']]),
            'target': unit['target'], 'supplied_task': unit.get('training_input', {}).get('task', unit.get('task')),
            'intended_person': unit.get('intended_person', unit.get('observation', {}).get('intended_person')),
            'issues': issues, 'visual_review_status': 'pending', 'training_ready': False,
            'limits': 'Identity and timing checks only. No automatic observed defect, anatomical correctness or source-language fidelity verdict.'}


def attach_visual_review(record, review):
    """Bind an explicit source/frame-grounded decision, not metadata-as-truth."""
    required = ('reviewed_frame_sha256s', 'visible_evidence', 'decision', 'reason')
    if any(not review.get(k) for k in required):
        raise ValueError('Actual frame identities and explicit review required')
    if review['decision'] not in ('candidate_with_explicit_context', 'needs_revision', 'exclude'):
        raise ValueError('Explicit non-acceptance audit decision required')
    frames = record.get('delivered_frames', [])
    if not frames or review['reviewed_frame_sha256s'] != [f['sha256'] for f in frames]:
        raise ValueError('Review must bind every delivered frame in order')
    result = dict(record, visual_review=review, visual_review_status='reviewed')
    # An audit candidate is never automatically a runnable training example.
    result['training_ready'] = False
    return result
