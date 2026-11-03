"""Explicit reference-matching tempo comparisons; no universal speed standard."""
import math

CUES={
    ('descent','faster'): 'Lower a little more slowly.',
    ('descent','slower'): 'Lower a little quicker.',
    ('ascent','faster'): 'Stand up a little more slowly.',
    ('ascent','slower'): 'Stand up a little quicker.',
}


def valid_interval(value):
    return (isinstance(value,(list,tuple)) and len(value)==2
            and all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) for v in value)
            and 0<=value[0]<=value[1])


def conservative_reference_band(interval,tolerance=.2):
    if not valid_interval(interval) or interval[0]<=0 or not 0<=tolerance<1:
        raise ValueError('Positive reference interval and relative tolerance required')
    return [(1-tolerance)*interval[0],(1+tolerance)*interval[1]]


def compare_tempo(descent_interval,ascent_interval,target_bands,*,eligible,match_reference_goal,
                  completed_rep,measurement_kind,target_kind):
    result=dict(phase=None,direction=None,cue=None,reason='reference_overlap_or_match')
    if not (eligible and match_reference_goal and completed_rep):
        return dict(result,reason='ineligible_or_incomplete')
    if measurement_kind!=target_kind:
        return dict(result,reason='incompatible_timing_semantics')
    if not valid_interval(descent_interval) or not valid_interval(ascent_interval):
        return dict(result,reason='unmeasured_phase')
    for phase,query in [('descent',descent_interval),('ascent',ascent_interval)]:
        band=target_bands[phase]
        if not valid_interval(band) or band[0]<=0:raise ValueError('Invalid target band')
        direction='faster' if query[1]<band[0] else 'slower' if query[0]>band[1] else None
        if direction:return dict(phase=phase,direction=direction,cue=CUES[phase,direction],reason='outside_explicit_reference_band')
    return result


def warp_phase_time(t,start,end,factor):
    if not all(math.isfinite(v) for v in [t,start,end,factor]) or end<=start or factor<=0:
        raise ValueError('Finite ordered phase bounds and positive clock factor required')
    if t<start:return t
    if t<=end:return start+(t-start)*factor
    return t+(end-start)*(factor-1)
