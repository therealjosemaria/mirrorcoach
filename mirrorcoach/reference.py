"""Experimental causal accepted-reference tracker; no form verdict or speech.

Consumes already-extracted 3D angles. A phase/residual describes correspondence
to one reference; it is not anatomical accuracy, a fault label or a safety score.
"""
from __future__ import annotations

import math
from numbers import Real

KEYS=('left_knee_degrees','right_knee_degrees','left_hip_degrees','right_hip_degrees')
WEIGHTS=(2.,2.,1.,1.)


def valid_feature_row(row):
    """Reject invalid confidence/geometry instead of treating it as visible motion."""
    def within(value, low, high):
        return (isinstance(value, Real) and not isinstance(value, bool)
                and math.isfinite(value) and low <= value <= high)

    return all(within(row.get(key), 0., 180.)
               and within(row.get(key.replace('_degrees', '_visibility')), .6, 1.)
               for key in KEYS)


class ReferenceTracker:
    def __init__(self, reference, *, max_step=3, step_penalty=.001, max_gap=.25):
        self.reference=reference
        self.poses=[tuple(p) for p in reference['poses']]
        self.times=reference['times'];self.top=reference['top'];self.scales=reference['scales']
        values=[*self.times,*self.top,*self.scales,*reference['boundaries'].values()]
        if len(self.poses)<3 or len(self.poses)!=len(self.times) or len(self.top)!=4 or len(self.scales)!=4 or any(s<=0 for s in self.scales) or any(not math.isfinite(v) for v in values) or any(b<=a for a,b in zip(self.times,self.times[1:])):
            raise ValueError('Invalid reference dimensions/scales/time')
        if any(len(p)!=4 or any(not math.isfinite(v) for v in p) for p in self.poses):
            raise ValueError('Finite four-angle templates required')
        if max_step<1 or step_penalty<0 or max_gap<=0:
            raise ValueError('Invalid tracker configuration')
        self.max_step=max_step;self.penalty=step_penalty;self.max_gap=max_gap
        self.last_time=None;self.generation=0;self.costs=None

    def phase(self,index):
        if index in (0,len(self.poses)-1):return 'standing'
        t=self.times[index];b=self.reference['boundaries']
        return 'descent' if t<b['bottom_reached'] else 'bottom_hold' if t<b['ascent_start'] else 'ascent'

    def update(self,row):
        t=row['seconds']
        if not math.isfinite(t) or self.last_time is not None and t<=self.last_time:
            raise ValueError('Finite increasing capture time required')
        gap=self.last_time is not None and t-self.last_time>self.max_gap
        self.last_time=t
        values=[row.get(k) for k in KEYS]
        valid=valid_feature_row(row)
        if gap or not valid:
            self.costs=None;self.generation+=1
            return {'seconds':t,'phase':'unknown','status':'tracking_reset','generation':self.generation}
        normalized=tuple((self.top[i]-values[i])/self.scales[i] for i in range(4))
        progress=sum(w*x for w,x in zip(WEIGHTS,normalized))/sum(WEIGHTS)
        if self.costs is None:
            if progress>.12:
                return {'seconds':t,'phase':'unknown','status':'awaiting_reference_start','generation':self.generation}
            self.costs=[0.]+[math.inf]*(len(self.poses)-1)
        previous=self.costs;current=[]
        for i,pose in enumerate(self.poses):
            candidates=[previous[i]]
            for step in range(1,min(self.max_step,i)+1):
                if i-step==0 and progress<.05:continue
                candidates.append(previous[i-step]+self.penalty*step)
            if i==0 and progress>.05:candidates.append(previous[-1]+self.penalty)
            error=sum(w*(x-y)**2 for w,x,y in zip(WEIGHTS,normalized,pose))/sum(WEIGHTS)
            current.append(min(candidates)+error)
        best=min(range(len(current)),key=current.__getitem__);minimum=current[best]
        self.costs=[c-minimum for c in current]
        per_phase={}
        for i,c in enumerate(current):per_phase[self.phase(i)]=min(c,per_phase.get(self.phase(i),math.inf))
        sorted_costs=sorted(per_phase.values())
        margin=sorted_costs[1]-sorted_costs[0]
        expected=[self.top[i]-self.poses[best][i]*self.scales[i] for i in range(4)]
        residuals={k:values[i]-expected[i] for i,k in enumerate(KEYS)}
        return {'seconds':t,'phase':self.phase(best),'status':'provisional_reference_correspondence',
                'reference_seconds':self.times[best],'generation':self.generation,
                'normalized_distance':math.sqrt(sum(w*(x-y)**2 for w,x,y in zip(WEIGHTS,normalized,self.poses[best]))/sum(WEIGHTS)),
                'phase_cost_margin_not_probability':margin if math.isfinite(margin) else None,
                'signed_angle_residual_degrees':residuals}


class DirectionalReferenceTracker(ReferenceTracker):
    """Direction-constrained phase comparator; still a development model."""
    def __init__(self,reference,*,top_settle_seconds,minimum_turn_excursion=.8,relative_motion=False,resume_descent=False,reference_descent_seconds=None,confirm_top_reversal=False):
        super().__init__(reference)
        if not math.isfinite(top_settle_seconds) or top_settle_seconds<0:
            raise ValueError('Nonnegative finite settling time required')
        self.settle=top_settle_seconds;self.state='standing';self.previous_progress=None
        self.top_since=None;self.peak=0.;self.acquired=False
        if not math.isfinite(minimum_turn_excursion) or minimum_turn_excursion<=0:
            raise ValueError('Positive finite motion excursion required')
        self.minimum_turn_excursion=minimum_turn_excursion;self.relative_motion=relative_motion
        self.resume_descent=resume_descent;self.motion_origin=0.;self.turn_progress=None
        if reference_descent_seconds is not None and (not math.isfinite(reference_descent_seconds) or reference_descent_seconds<=0):
            raise ValueError('Positive finite reference descent duration required')
        self.reference_descent_seconds=reference_descent_seconds
        self.descent_started_at=None;self.descent_elapsed=None
        self.confirm_top_reversal=confirm_top_reversal;self.near_top_minimum=None

    def update(self,row):
        t=row['seconds']
        if not math.isfinite(t) or self.last_time is not None and t<=self.last_time:
            raise ValueError('Finite increasing capture time required')
        previous_time=self.last_time;gap=previous_time is not None and t-previous_time>self.max_gap
        self.last_time=t;values=[row.get(k) for k in KEYS]
        valid=valid_feature_row(row)
        if gap or not valid:
            self.generation+=1;self.acquired=False;self.previous_progress=None;self.top_since=None
            self.state='standing';self.peak=0.;self.turn_progress=None
            self.descent_started_at=None;self.descent_elapsed=None
            self.near_top_minimum=None
            return {'seconds':t,'phase':'unknown','status':'tracking_reset','generation':self.generation}
        normalized=tuple((self.top[i]-values[i])/self.scales[i] for i in range(4))
        progress=sum(w*x for w,x in zip(WEIGHTS,normalized))/sum(WEIGHTS)
        if not self.acquired:
            if progress>.12:return {'seconds':t,'phase':'unknown','status':'awaiting_reference_start','generation':self.generation}
            self.acquired=True;self.state='standing'
            self.motion_origin=progress if self.relative_motion else 0.
        progress-=self.motion_origin
        velocity=0. if self.previous_progress is None else (progress-self.previous_progress)/(t-previous_time)
        self.previous_progress=progress;self.peak=max(self.peak,progress)
        if self.state=='standing' and progress>.05 and velocity>.03:
            self.state='descent';self.peak=progress;self.top_since=None
            self.descent_started_at=t;self.descent_elapsed=None
            self.near_top_minimum=None
        elif self.state=='descent' and self.peak>=self.minimum_turn_excursion and velocity<=.03:
            self.state='bottom_hold';self.turn_progress=progress
            self.descent_elapsed=t-self.descent_started_at
        elif self.state=='bottom_hold':
            if self.resume_descent and progress>self.turn_progress+.02 and velocity>.03:
                self.state='descent'
            elif self.peak-progress>=.02 and velocity<-.03:self.state='ascent'
        elif self.state=='ascent':
            if progress<=.08:
                if self.top_since is None:self.top_since=t
                self.near_top_minimum=progress if self.near_top_minimum is None else min(self.near_top_minimum,progress)
                settle=self.settle
                if self.reference_descent_seconds is not None and self.descent_elapsed is not None:
                    settle*=self.descent_elapsed/self.reference_descent_seconds
                reversed_at_top=self.confirm_top_reversal and progress-self.near_top_minimum>=.02 and velocity>.03
                if t-self.top_since+1e-9>=settle or reversed_at_top:self.state='standing';self.peak=0.
            else:self.top_since=None;self.near_top_minimum=None
        eligible=[i for i in range(len(self.poses)) if self.phase(i)==self.state]
        best=min(eligible,key=lambda i:sum(w*(x-y)**2 for w,x,y in zip(WEIGHTS,normalized,self.poses[i])))
        expected=[self.top[i]-self.poses[best][i]*self.scales[i] for i in range(4)]
        return {'seconds':t,'phase':self.state,'status':'provisional_directional_reference_correspondence',
                'reference_seconds':self.times[best],'generation':self.generation,
                'normalized_distance':math.sqrt(sum(w*(x-y)**2 for w,x,y in zip(WEIGHTS,normalized,self.poses[best]))/sum(WEIGHTS)),
                'signed_angle_residual_degrees':{k:values[i]-expected[i] for i,k in enumerate(KEYS)}}
