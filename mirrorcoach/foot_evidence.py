"""Future data-admission consistency checks,not a vision model or output filter.

Reviews must describe the actual selected input,not merely the original video.
`supervised_target` is the decoded loss target,not a source packet's raw cue.
This does not make a student obey visibility and must never sanitize raw eval output.
"""
import re

VISIBILITY = {'both', 'partial', 'not_visible', 'uncertain'}
ROLES = {'instruction', 'demonstrated_reference', 'visibility_contrast', 'context_contrast'}


def validate_foot_evidence(record, *, require_demonstration=False):
    evidence = record.get('foot_input_evidence')
    if not isinstance(evidence, dict):
        raise ValueError('Missing actual-input foot review')
    identity = record.get('input_fingerprint')
    if not isinstance(identity, str) or not re.fullmatch(r'[0-9a-f]{64}', identity) or evidence.get('input_fingerprint') != identity:
        raise ValueError('Foot review does not match actual model input')
    selected = record.get('input_frame_ids')
    reviewed = evidence.get('frames', [])
    if not isinstance(selected, list) or not selected or len(set(selected)) != len(selected):
        raise ValueError('Missing or duplicate selected frame IDs')
    ids = [f.get('frame_id') for f in reviewed]
    if len(set(ids)) != len(ids) or set(ids) != set(selected):
        raise ValueError('Review must cover exactly the actual selected frames')
    if any(f.get('feet') not in VISIBILITY for f in reviewed):
        raise ValueError('Invalid foot visibility state')
    role = evidence.get('role')
    if role not in ROLES:
        raise ValueError('Foot instruction/reference/contrast role required')
    target = record.get('supervised_target')
    if not isinstance(target, dict) or 'cue' not in target:
        raise ValueError('Explicit actual supervised target required')
    cue = target['cue']
    if cue is not None and (not isinstance(cue, str) or not cue.strip()):
        raise ValueError('Invalid foot cue')
    visible = {f['frame_id'] for f in reviewed if f['feet'] in {'both', 'partial'}}
    if cue is None:
        if role == 'visibility_contrast' and visible:
            raise ValueError('Invisible-feet contrast conflicts with its input review')
        return record
    if role in {'visibility_contrast', 'context_contrast'} or not visible:
        raise ValueError('Non-null foot cue conflicts with contrast or invisible feet')
    if require_demonstration:
        if role != 'demonstrated_reference' or not evidence.get('observed_attribute'):
            raise ValueError('Instruction alone is not an observed positive reference')
        witnesses = evidence.get('attribute_frame_ids', [])
        if not witnesses or not set(witnesses) <= visible:
            raise ValueError('Reference attribute needs reviewed visible-frame witnesses')
        if evidence.get('attribute') in {'stance_width', 'toe_direction'}:
            both = {f['frame_id'] for f in reviewed if f['feet'] == 'both'}
            if not set(witnesses) <= both:
                raise ValueError('Width/direction reference lacks both-feet witnesses')
    return record
