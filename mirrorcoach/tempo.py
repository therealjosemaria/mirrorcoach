"""Causal post-rep timing refinement; all alignment input precedes emission time."""
import math

from .alignment import align,mapped_boundaries,durations
from .reference import KEYS


class CausalTempoTracker:
    def __init__(self,reference,*,pre_roll_seconds=1.,max_cycle_seconds=30.,maximum_alignment_lag_seconds=.75):
        if not math.isfinite(pre_roll_seconds) or not math.isfinite(max_cycle_seconds) or pre_roll_seconds<0 or max_cycle_seconds<=0:
            raise ValueError('Finite nonnegative pre-roll and positive cycle limit required')
        self.reference=reference;self.pre_roll=pre_roll_seconds;self.maximum=max_cycle_seconds
        if not math.isfinite(maximum_alignment_lag_seconds) or maximum_alignment_lag_seconds<0:
            raise ValueError('Finite nonnegative alignment evidence age required')
        self.maximum_alignment_lag=maximum_alignment_lag_seconds
        self.buffer=[];self.active=None;self.last_phase=None;self.last_time=None;self.last_completed=None;self.last_refined_end=None

    def _record(self,t,reason):
        marks={key:self.active.get(key) for key in self.reference['boundaries']}
        full=all(value is not None for value in marks.values())
        result={'generated_at':t,'causal_detected_boundaries':marks,'causal_durations_seconds':durations(marks),
                'fully_bounded_cycle':full,'status':reason,'top_pause_before_seconds':None,
                'causal_top_pause_before_seconds':self.active.get('top_pause_before_seconds'),
                'refined_boundaries':None,'refined_durations_seconds':None}
        if full:
            start=self.active['buffer_start'];window=[r for r in self.buffer if start<=r['seconds']<=t]
            query=[tuple((self.reference['top'][i]-r[key])/self.reference['scales'][i] for i,key in enumerate(KEYS)) for r in window]
            path,score=align(self.reference['poses'],query)
            refined=mapped_boundaries(self.reference,[r['seconds'] for r in window],path)
            if any(value is not None and value>t for value in refined.values()):raise AssertionError('Future time in refined result')
            if refined['standing_reached'] is None or t-refined['standing_reached']>self.maximum_alignment_lag:
                result.update(fully_bounded_cycle=False,status='return_alignment_censored',
                              rejected_refined_boundaries=refined,
                              rejection_reason='Alignment does not support a sufficiently recent detected return')
                self.active=None
                return result
            result.update(refined_boundaries=refined,refined_durations_seconds=durations(refined),
                          alignment_mean_squared_distance=score,source_frame_time_max=window[-1]['seconds'],
                          top_pause_before_seconds=None if self.last_refined_end is None else refined['descent_start']-self.last_refined_end)
            self.last_refined_end=refined['standing_reached']
            self.last_completed=t
        self.active=None
        return result

    def update(self,row,phase_output):
        t=row['seconds'];phase=phase_output['phase']
        if not math.isfinite(t) or self.last_time is not None and t<=self.last_time:raise ValueError('Finite increasing query time required')
        if abs(phase_output['seconds']-t)>1e-9:raise ValueError('Feature/phase clock mismatch')
        gap=self.last_time is not None and t-self.last_time>.25;self.last_time=t
        if phase=='unknown' or gap:
            result=self._record(t,'tracking_gap_censored') if self.active else None
            self.buffer=[];self.last_phase='unknown';self.last_completed=None;self.last_refined_end=None
            return result
        if any(row.get(k) is None or not math.isfinite(row[k]) for k in KEYS):raise ValueError('Phase/feature visibility mismatch')
        self.buffer.append(dict(row));self.buffer=[r for r in self.buffer if r['seconds']>=t-self.maximum-self.pre_roll]
        if self.active and t-self.active.get('descent_start',t)>self.maximum:
            return self._record(t,'cycle_time_limit_censored')
        result=None
        if phase!=self.last_phase:
            if phase=='descent':
                if self.active and 'ascent_start' not in self.active:
                    self.active.pop('bottom_reached',None)
                else:
                    if self.active:result=self._record(t,'new_descent_before_return_censored')
                    start=max(self.buffer[0]['seconds'],t-self.pre_roll,self.last_completed if self.last_completed is not None else -math.inf)
                    self.active={'descent_start':t,'buffer_start':start,
                                 'top_pause_before_seconds':None if self.last_completed is None else t-self.last_completed}
            elif phase in ('bottom_hold','ascent'):
                if self.active is None:self.active={'buffer_start':self.buffer[0]['seconds']}
                key='bottom_reached' if phase=='bottom_hold' else 'ascent_start'
                self.active.setdefault(key,t)
            elif phase=='standing' and self.active and 'ascent_start' in self.active:
                self.active['standing_reached']=t;result=self._record(t,'completed_with_past_only_refinement')
        self.last_phase=phase
        return result

    def finish(self):
        return self._record(self.last_time,'stream_end_censored') if self.active else None
