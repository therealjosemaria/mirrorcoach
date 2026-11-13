"""Opt-in delivery policy; the previous GatedCoach and results stay unchanged."""
import sys,math
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'research/activity-coaching-replay-2026-11-12')]
from gate import GatedCoach
from mirrorcoach.technique_session import LiveCueQueue
from mirrorcoach.recent_coaching_observation import retain_pending_hip


class RecentHipCoach(GatedCoach):
    def __init__(self,durations):
        super().__init__('setup_aware',durations)
        self.queue=LiveCueQueue(pause_seconds=2.,maximum_age=6.)
        self.retention_trace=[]

    def observe(self,time,*,context,activity,assessments=(),stage='practice',attempt='known_set',
                current_pose_time=None,current_pose_available_at=None,hip_observable=False,
                selected_reference_id='hip-start-source-guidance-v1'):
        # Other components and corrections retain the prior one-second freshness
        # limit. A recent-observation allowance applies only to pending hip praise.
        for component,event in list(self.queue.pending.items()):
            limit=6. if component=='hips' and event['outcome']=='affirmation' else 1.
            if time-event['evidence'].get('native_time',-math.inf)>limit:
                self.queue.invalidate(component=component,reason='original_component_evidence_expired')
        pending=self.queue.pending.get('hips')
        rows,decision=retain_pending_hip(assessments,pending,now=time,context_id=context,activity=activity,
            selected_reference_id=selected_reference_id,current_pose_time=current_pose_time,
            current_pose_available_at=current_pose_available_at,hip_observable=hip_observable)
        if pending and not decision['retained'] and decision['reason']!='current_measurement_or_non_neutral_unavailability':
            self.queue.invalidate(component='hips',reason=decision['reason'])
        row=super().observe(time,context=context,activity=activity,assessments=rows,stage=stage,attempt=attempt)
        self.retention_trace.append(dict(time=time,decision=decision,raw_assessments=deepcopy(list(assessments))))
        return row
