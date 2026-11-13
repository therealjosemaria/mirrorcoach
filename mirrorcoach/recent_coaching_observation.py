"""Keep a confirmed queued observation useful through a neutral squat phase.

This opt-in adapter does not create coaching events, estimate posture, extend a
set, or treat missing evidence as a match. The caller supplies active context and
current observability; the original TechniqueSession still owns confirmation
and playback acknowledgement.
"""
from copy import deepcopy
import math


NEUTRAL_HIP_REASONS = frozenset({
    'not_admitted_side_lowering',
    'observations do not establish the required knee-bending window',
})


def retain_pending_hip(assessments, pending, *, now, context_id, activity,
                       selected_reference_id, current_pose_time,
                       current_pose_available_at, hip_observable,
                       maximum_age=6., current_pose_maximum_age=1.):
    """Return copied assessments plus an auditable delivery-admission decision.

    Only an already offered pending hip affirmation can bridge a neutral phase.
    It keeps its original evidence identity, time, value and reference. Therefore
    passing it through the session again does not count as a new measurement.
    A current contrary assessment goes through unchanged and cancels old praise.
    """
    def finite(x):return type(x) in (int, float) and math.isfinite(x)
    if (not finite(now) or not finite(maximum_age) or maximum_age <= 0
            or not finite(current_pose_maximum_age) or current_pose_maximum_age < 0):
        raise ValueError('Finite clock and positive bounded retention required')
    rows=deepcopy(list(assessments))
    decision={'retained':False,'reason':'no_pending_hip_affirmation'}
    if not pending or pending.get('component')!='hips' or pending.get('outcome')!='affirmation':
        return rows,decision
    evidence=pending.get('evidence',{})
    def reject(reason):return rows,dict(decision,reason=reason)
    if evidence.get('relation')!='inside' or evidence.get('phase') not in ('initiation','lowering'):
        return reject('pending_observation_not_confirmed_lowering_match')
    if pending.get('context_id')!=context_id or activity!='active':
        return reject('context_changed_or_activity_not_active')
    if (not selected_reference_id or pending.get('reference_id')!=selected_reference_id
            or evidence.get('reference_id')!=selected_reference_id):
        return reject('selected_reference_changed')
    original=evidence.get('native_time');arrival=evidence.get('pose_available_at')
    if (not finite(original) or not finite(arrival) or original>arrival or arrival>now
            or not 0<=now-original<=maximum_age):
        return reject('original_observation_future_missing_or_expired')
    if (hip_observable is not True or not finite(current_pose_time)
            or not finite(current_pose_available_at) or current_pose_time<original
            or not current_pose_time<=current_pose_available_at<=now
            or not 0<=now-current_pose_time<=current_pose_maximum_age):
        return reject('current_hip_pose_missing_stale_or_future')
    indices=[i for i,row in enumerate(rows) if row.get('component')=='hips']
    if len(indices)!=1:return reject('one_current_hip_assessment_required')
    i=indices[0];current=rows[i]
    if current.get('relation')!='unavailable' or current.get('reason') not in NEUTRAL_HIP_REASONS:
        return reject('current_measurement_or_non_neutral_unavailability')
    rows[i]=deepcopy(evidence)
    return rows,dict(retained=True,reason='recent_confirmed_observation_waiting_for_speech',
        event_id=pending['id'],evidence_id=evidence['evidence_id'],native_time=original,
        age_seconds=now-original,maximum_age_seconds=maximum_age)
