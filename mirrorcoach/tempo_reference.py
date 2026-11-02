"""Descriptive accepted-tempo statistics; no assumed normality or safety cutoff."""
import math
from numbers import Real

METRICS=('descent','bottom_hold','ascent','total')


def valid_durations(values):
    if not isinstance(values,dict):return False
    for key in METRICS:
        value=values.get(key)
        if not isinstance(value,Real) or isinstance(value,bool) or not math.isfinite(value) or value<0:return False
    return values['total']>0 and abs(sum(values[k] for k in METRICS[:3])-values['total'])<1e-6


def weighted_quantile(pairs,q):
    ordered=sorted(pairs);target=q*sum(w for _,w in ordered);cumulative=0.
    for value,weight in ordered:
        cumulative+=weight
        if cumulative>=target-1e-12:return value
    return ordered[-1][0]


def fit_tempo_profile(sources):
    if not sources or len({s['id'] for s in sources})!=len(sources) or len({s['video_sha256'] for s in sources})!=len(sources):
        raise ValueError('Distinct source IDs and recording hashes required')
    summaries={};stored=[]
    for source in sources:
        cycles=source['cycles']
        if not cycles or any(not valid_durations(c) for c in cycles):raise ValueError('Complete finite observed durations required')
        stored.append({'id':source['id'],'video_sha256':source['video_sha256'],'review_record':source['review_record'],
                       'cycles':[{k:float(c[k]) for k in METRICS} for c in cycles]})
    for key in METRICS:
        pairs=[(c[key],1./len(stored)/len(s['cycles'])) for s in stored for c in s['cycles']]
        mean=sum(v*w for v,w in pairs);variance=sum(w*(v-mean)**2 for v,w in pairs)
        summaries[key]={'mean_seconds':mean,'descriptive_sd_seconds':math.sqrt(variance),
                        'median_seconds':weighted_quantile(pairs,.5),'p10_seconds':weighted_quantile(pairs,.1),
                        'p90_seconds':weighted_quantile(pairs,.9),'observed_min_seconds':min(v for v,_ in pairs),
                        'observed_max_seconds':max(v for v,_ in pairs)}
    return {'schema_version':1,'model_type':'source_balanced_empirical_accepted_tempo','sources':stored,
            'source_recordings':len(stored),'complete_cycles':sum(len(s['cycles']) for s in stored),'statistics':summaries,
            'weighting':'Each recording has equal mass; cycles share that recording mass equally.',
            'limits':'Descriptive empirical distribution only; SD is not a standard error, Gaussian probability or approved tolerance. Correlated cycles are not independent people. Generated boundaries retain estimator error.'}


class TempoReference:
    def __init__(self,model):
        if model.get('model_type')!='source_balanced_empirical_accepted_tempo':raise ValueError('Unsupported tempo model')
        # Recompute from provenance-bearing samples rather than trusting cached statistics.
        self.model=fit_tempo_profile(model['sources'])

    def describe(self,durations):
        if not valid_durations(durations):return {'status':'incomplete_or_invalid_timing','metrics':None}
        result={}
        for key in METRICS:
            stats=self.model['statistics'][key];v=durations[key];sd=stats['descriptive_sd_seconds']
            result[key]={'observed_seconds':v,**stats,'difference_from_mean_seconds':v-stats['mean_seconds'],
                         'descriptive_standard_deviations_from_mean':None if sd==0 else (v-stats['mean_seconds'])/sd,
                         'within_observed_training_range':stats['observed_min_seconds']<=v<=stats['observed_max_seconds']}
        return {'status':'descriptive_comparison_only','metrics':result,
                'limits':'Inside/outside observed range is not right/wrong. No correctness, safety or normality probability.'}
