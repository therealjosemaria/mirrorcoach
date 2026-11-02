"""Reviewed subject/scope overlays; do not infer labels or silently repair targets."""
import re

PHASE_KINDS = {'movement_episode', 'upright_setup_only', 'held_pose_only', 'limited_visibility_only'}
_ACTIVITY_WORDS = re.compile(r'\b(squat|squatting|standing|kneeling|bending|lowering|rising|moving)\b', re.I)


def apply_subject_scope(prompt, repair):
    """Add neutral target identity and global scope, never an observed activity label."""
    subject = repair.get('subject_wording', '')
    if not subject or _ACTIVITY_WORDS.search(subject):
        raise ValueError('Subject must identify appearance/position without leaking activity')
    for generic in ('Focus on the demonstrator,not reflections or another coach.',
                    'Focus on the foreground demonstrator, not a mirror reflection.'):
        prompt = prompt.replace(generic, '')
    return ('Target person: ' + subject + '. Activity scope: use supported visible '
            'activity across the ordered interval, not only its final frame. Camera '
            'cuts do not establish one continuous repetition or phase duration. ' + prompt)


def validate_repaired_examples(examples, source_roles):
    """Require explicit review and training-family eligibility before any optimizer use.

    source_roles contains source_id, source_family_id, assigned_role from the
    frozen authority. Excluded rows stay in the audit, never in this input.
    """
    roles = {x['source_id']: x for x in source_roles}
    seen = set()
    for e in examples:
        key = e.get('id')
        if not key or key in seen:
            raise ValueError('Missing or duplicate example ID')
        seen.add(key)
        record, repair = e.get('record', {}), e.get('repair', {})
        role = roles.get(record.get('source_id'))
        if not role or role['assigned_role'] != 'training_pool' or role['source_family_id'] != record.get('source_family'):
            raise ValueError('Source/family is unassigned or held out')
        if repair.get('review_status') != 'admitted' or repair.get('subject_identity_confidence') != 'reviewed_unique':
            raise ValueError('Subject unresolved or row unreviewed/excluded')
        if repair.get('temporal_scope') != 'whole_interval_activity' or repair.get('phase_annotation_kind') not in PHASE_KINDS:
            raise ValueError('Unsupported phase or temporal scope')
        if not re.fullmatch(r'[a-f0-9]{64}', repair.get('evidence_sha256', '')):
            raise ValueError('Missing review identity')
        apply_subject_scope('', repair)
        if e.get('restored_hold'):
            if record.get('activity_state') != 'squat_hold_instruction' or record.get('conditional_teaching_target', {}).get('cue') is not None:
                raise ValueError('Restored hold must remain hold/abstention, not invented movement advice')
    return examples
