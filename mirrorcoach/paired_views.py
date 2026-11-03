"""Metadata preflight for synchronized full/context+torso experiments.

This validates supplied reviews and identity/timing, not pixels or posture quality.
"""
import math


def validate_paired_unit(unit):
    """Reject packaging/role leakage before either experimental arm is loaded."""
    if unit['official_role'] != 'training_pool':
        raise ValueError('This pilot must not consume official monitoring/final assets')
    if unit['pilot_role'] not in {'fit', 'development_holdout'}:
        raise ValueError('Explicit pilot allocation required')
    if unit['language'] != 'en' or unit['target'].get('correction') is not None:
        raise ValueError('English maintenance/instruction only; no invented defects')
    if not unit['source_sha256'] or not unit['actor_id']:
        raise ValueError('Source and intended actor required')
    if unit['observation'].get('spinal_curvature') is not None:
        raise ValueError('No precise spinal-curvature label supported')
    frames = unit['frames']
    if len(frames) != 4:
        raise ValueError('Exactly four synchronized source instants required')
    times = [f['source_time'] for f in frames]
    if not all(math.isfinite(t) for t in times) or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Strictly ordered finite source times required')
    positive = unit['target'].get('cue') is not None
    for f in frames:
        for name in ('context', 'torso'):
            v = f[name]
            if (v['actor_id'], v['source_time']) != (unit['actor_id'], f['source_time']):
                raise ValueError('Views must share actor and exact source timestamp')
            if v['canvas'] != [384, 192] or not v['aspect_preserved']:
                raise ValueError('Use matched letterboxed 384x192 canvases')
            if not v['sha256'] or not v['reviewed'] or v['answer_text_leakage']:
                raise ValueError('Hash and actual-view review without printed answers required')
        if positive and not f['torso']['shoulders_and_pelvis_visible']:
            raise ValueError('Positive torso cue needs shoulders and pelvis in actual crop')
    if positive and unit['cue_role'] not in {'affirmative_instruction', 'maintenance'}:
        raise ValueError('Instruction must not become an observed-defect target')
    # Control reuses the actual context frame references; no duplicate media files.
    return {'control': [[f['context'] for f in frames]] * 2,
            'paired': [[f['context'] for f in frames], [f['torso'] for f in frames]]}


def validate_paired_split(units):
    """Keep publisher/related source components separate across the local pilot."""
    seen = {}
    for u in units:
        validate_paired_unit(u)
        group = u['related_component_id']
        if group in seen and seen[group] != u['pilot_role']:
            raise ValueError('Related source component crosses pilot fit/holdout')
        seen[group] = u['pilot_role']
    return seen
