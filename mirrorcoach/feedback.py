"""Evidence-gated offline feedback planner; not wired to live speech."""
import math

from .tempo_reference import valid_durations


class FeedbackPlanner:
    def __init__(self,*,maximum_age_seconds=.75,minimum_interval_seconds=6.):
        if not math.isfinite(maximum_age_seconds) or maximum_age_seconds<0 or not math.isfinite(minimum_interval_seconds) or minimum_interval_seconds<0:
            raise ValueError('Finite nonnegative feedback limits required')
        self.maximum_age=maximum_age_seconds;self.interval=minimum_interval_seconds
        self.last_spoken=None;self.last_now=None;self.seen=set()

    def plan(self,record,*,now,activity_confirmed=False):
        if not math.isfinite(now) or self.last_now is not None and now<self.last_now:raise ValueError('Finite monotonic planner time required')
        self.last_now=now
        base={'generated_at':now,'spoken_text':None,'posture_status':'unsupported_correction_mapping',
              'posture_correction':None,'limits':'No validated mapping from reference distance to a useful posture correction. Tempo is descriptive, not right/wrong.'}
        t=record.get('generated_at');source_time=record.get('source_frame_time_max')
        if not isinstance(t,(int,float)) or not math.isfinite(t) or t>now or source_time is not None and (not math.isfinite(source_time) or source_time>t):
            return {**base,'status':'invalid_or_future_evidence'}
        if not record.get('fully_bounded_cycle') or not valid_durations(record.get('refined_durations_seconds')):
            return {**base,'status':'incomplete_or_invalid_cycle'}
        if now-t>self.maximum_age:return {**base,'status':'stale_evidence'}
        endpoint=(record.get('refined_boundaries') or {}).get('standing_reached')
        if not isinstance(endpoint,(int,float)) or not math.isfinite(endpoint) or endpoint>t:
            return {**base,'status':'invalid_or_missing_motion_endpoint'}
        if now-endpoint>self.maximum_age:return {**base,'status':'stale_motion_evidence'}
        durations=record['refined_durations_seconds']
        text=f"Estimated lowering {durations['descent']:.1f}, rising {durations['ascent']:.1f} seconds."
        if activity_confirmed is not True:
            return {**base,'status':'activity_unverified','diagnostic_tempo_proposal':text}
        if t in self.seen:return {**base,'status':'duplicate_cycle'}
        self.seen.add(t)
        if self.last_spoken is not None and now-self.last_spoken<self.interval:return {**base,'status':'speech_cooldown'}
        self.last_spoken=now
        return {**base,'status':'descriptive_tempo_only','spoken_text':text,'source_cycle_generated_at':t}
