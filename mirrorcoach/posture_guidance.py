"""Experimental reference-conditioned coaching drafts, not whole-form verdicts."""
import math
import statistics

from .reference import KEYS,valid_feature_row

FEATURES=('left_knee_bend','right_knee_bend','left_hip_minus_knee','right_hip_minus_knee')


def measure_cycle(rows,record):
    if not record.get('fully_bounded_cycle'):return None
    marks=record.get('refined_boundaries');generated=record.get('generated_at')
    if not marks or generated is None:return None
    ordered=[marks.get(k) for k in ('descent_start','bottom_reached','ascent_start','standing_reached')]
    if any(v is None or not math.isfinite(v) for v in ordered) or ordered!=sorted(ordered) or not math.isfinite(generated):return None
    start,bottom,ascent,end=ordered
    if end>generated or generated-end>.75:return None
    past=[r for r in rows if r['seconds']<=generated+1e-9]
    times=[r['seconds'] for r in past]
    if len(times)<3 or any(not math.isfinite(t) for t in times) or any(b<=a for a,b in zip(times,times[1:])):return None
    dt=statistics.median(b-a for a,b in zip(times,times[1:]))
    cycle=[r for r in past if start-dt-1e-9<=r['seconds']<=end+1e-9]
    if not cycle or any(not valid_feature_row(r) for r in cycle) or any(b['seconds']-a['seconds']>.25+1e-9 for a,b in zip(cycle,cycle[1:])):return None
    low=[r for r in cycle if bottom-dt-1e-9<=r['seconds']<=ascent+dt+1e-9]
    top=[r for r in cycle if end-2*dt-1e-9<=r['seconds']<=end+1e-9]
    if min(len(low),len(top))<2:return None
    neutral={k:statistics.median(r[k] for r in top) for k in KEYS}
    lowered={k:statistics.median(r[k] for r in low) for k in KEYS}
    bend={k:neutral[k]-lowered[k] for k in KEYS}
    spans={k:max(r[k] for r in top)-min(r[k] for r in top)+max(r[k] for r in low)-min(r[k] for r in low) for k in KEYS}
    values={};uncertainty={}
    for side in ('left','right'):
        knee=side+'_knee_degrees';hip=side+'_hip_degrees'
        values[side+'_knee_bend']=bend[knee]
        values[side+'_hip_minus_knee']=bend[hip]-bend[knee]
        uncertainty[side+'_knee_bend']=spans[knee]
        uncertainty[side+'_hip_minus_knee']=spans[hip]+spans[knee]
    return {'features_degrees':values,'support_window_spans_degrees':uncertainty,
            'neutral_angles_degrees':neutral,'bottom_angles_degrees':lowered,
            'neutral_frame_times':[r['seconds'] for r in top],'bottom_frame_times':[r['seconds'] for r in low],
            'generated_at':generated,'standing_reached':end,
            'limits':'Relative estimated angles, not calibrated anatomy. Standing and bottom events are inferred; window spans are not calibrated pose uncertainty.'}


def fit_guidance(sources,*,pooled_knee=False,shared_measurement_quality=False):
    if not sources or len({s['id'] for s in sources})!=len(sources):raise ValueError('Distinct accepted sources required')
    patterns=[]
    for source in sources:
        samples=source['measurements']
        if not samples:raise ValueError('Accepted cycle measurements required')
        limits={}
        for key in FEATURES:
            values=[s['features_degrees'][key] for s in samples]
            spans=[s['support_window_spans_degrees'][key] for s in samples]
            if any(not math.isfinite(v) for v in values+spans) or any(s<0 for s in spans):raise ValueError('Finite measurements/spans required')
            limits[key]={'minimum':min(values),'maximum':max(values),'measurement_margin':max(1.,max(spans))}
        pattern={'source_id':source['id'],'source_video_sha256':source['video_sha256'],'accepted_cycles':len(samples),'limits':limits}
        if pooled_knee:
            means=[(s['features_degrees'][FEATURES[0]]+s['features_degrees'][FEATURES[1]])/2 for s in samples]
            gaps=[abs(s['features_degrees'][FEATURES[0]]-s['features_degrees'][FEATURES[1]]) for s in samples]
            spans=[s['support_window_spans_degrees'][FEATURES[0]]+s['support_window_spans_degrees'][FEATURES[1]] for s in samples]
            pattern['knee_mean_limits']={'minimum':min(means),'maximum':max(means),'measurement_margin':max(1.,max(spans)/2)}
            pattern['estimated_side_difference_limit']=max(gaps)+max(1.,max(spans))
        patterns.append(pattern)
    model={'schema_version':1,'model_type':'standing_relative_accepted_posture_envelopes','feature_keys':list(FEATURES),'patterns':patterns,
            'selection':'One fixed per-source empirical envelope; maximum observed support-window span, minimum1degree numerical margin. No Gaussian probability or fault labels.',
            'limits':'Research coaching drafts toward selected references. Only knee-bend and hip/knee movement assessed; no whole-form/safety guarantee. Margins and cue application not expert-validated.'}
    if shared_measurement_quality:
        if not pooled_knee:raise ValueError('Pooled measurement features required')
        model['measurement_side_difference_limit']=max(p['estimated_side_difference_limit'] for p in patterns)
    return model


class PostureGuidance:
    def __init__(self,model):
        if model.get('feature_keys')!=list(FEATURES) or not model.get('patterns'):raise ValueError('Unsupported posture-guidance model')
        self.model=model
        self.feature_scoped=model.get('feedback_policy')=='feature_scoped'
        for pattern in model['patterns']:
            for key in FEATURES:
                bound=pattern['limits'][key]
                if any(not math.isfinite(bound[k]) for k in ('minimum','maximum','measurement_margin')) or bound['minimum']>bound['maximum'] or bound['measurement_margin']<0:raise ValueError('Invalid reference envelope')

    def suggest(self,measurement):
        base={'candidate_text':None,'corrective':False,'validation_status':'research_draft_not_independently_validated',
              'not_assessed':['foot loading','knee tracking','spinal shape','pain or mobility']}
        if measurement is None:return {**base,'status':'insufficient_cycle_evidence'}
        values=measurement['features_degrees']
        if any(k not in values or not math.isfinite(values[k]) for k in FEATURES):return {**base,'status':'invalid_features'}
        if min(values['left_knee_bend'],values['right_knee_bend'])<=0:return {**base,'status':'unsupported_movement'}
        if self.feature_scoped and 'measurement_side_difference_limit' in self.model:
            difference=abs(values['left_knee_bend']-values['right_knee_bend'])
            if difference>self.model['measurement_side_difference_limit']:
                return {**base,'status':'side_comparison_uncertain','estimated_side_difference':difference,
                        'measurement_coverage_limit':self.model['measurement_side_difference_limit']}
        variants=[('direct',values),('bilateral_swap',dict(zip(FEATURES,[values[FEATURES[i]] for i in (1,0,3,2)])))]
        choices=[]
        for orientation,query in variants:
            for pattern in self.model['patterns']:
                outside={};directions={}
                for key in FEATURES:
                    bounds=pattern['limits'][key];lo=bounds['minimum']-bounds['measurement_margin'];hi=bounds['maximum']+bounds['measurement_margin']
                    directions[key]=-1 if query[key]<lo else 1 if query[key]>hi else 0
                    outside[key]=max(0.,lo-query[key],query[key]-hi)/max(1.,hi-lo)
                choices.append((max(outside.values()),sum(outside.values()),orientation,pattern,query,directions))
        if self.feature_scoped:
            def knee_compatible(p):
                if 'knee_mean_limits' not in p[3]:return all(p[5][k]==0 for k in FEATURES[:2])
                bounds=p[3]['knee_mean_limits'];mean=(p[4][FEATURES[0]]+p[4][FEATURES[1]])/2
                return (bounds['minimum']-bounds['measurement_margin']<=mean<=bounds['maximum']+bounds['measurement_margin']
                        and abs(p[4][FEATURES[0]]-p[4][FEATURES[1]])<=self.model.get('measurement_side_difference_limit',p[3]['estimated_side_difference_limit']))
            compatible=[p for p in choices if knee_compatible(p)]
            if compatible:
                chosen=min(compatible,key=lambda p:sum(abs(p[4][k]-(p[3]['limits'][k]['minimum']+p[3]['limits'][k]['maximum'])/2) for k in FEATURES[:2]))
                _,_,orientation,pattern,query,direction=chosen
                result={**base,'reference_source_id':pattern['source_id'],'comparison_orientation':orientation,
                        'measured_features_degrees':query,'reference_limits_degrees':pattern['limits'],'outside_direction':direction,
                        'supported_component':'mean knee-bend excursion' if 'knee_mean_limits' in pattern else 'bilateral knee-bend range',
                        'hip_pattern_assessment':'unresolved unless both sides exceed all knee-compatible references'}
                if 'knee_mean_limits' in pattern:
                    result['not_assessed']=base['not_assessed']+['true left-right symmetry']
                    result['knee_mean_reference_limits']=pattern['knee_mean_limits']
                    result['estimated_side_difference_limit']=self.model.get('measurement_side_difference_limit',pattern['estimated_side_difference_limit'])
                if all(all(p[5][k]==1 for k in FEATURES[2:]) for p in compatible):
                    return {**result,'status':'reference_coordination_suggestion','corrective':True,
                            'supported_component':'bilateral hip-to-knee movement relative to knee-matched references',
                            'hip_pattern_assessment':'both sides exceed every knee-compatible reference envelope',
                            'candidate_text':'Keep your chest lifted as your hips and knees bend together.'}
                return {**result,'status':'reference_range_reinforcement',
                        'candidate_text':'Keep that overall knee-bend range consistent on your next repetition.' if 'knee_mean_limits' in pattern else 'Keep that knee-bend range consistent on your next repetition.'}
            if all(all(p[5][k]==-1 for k in FEATURES[:2]) for p in choices):
                _,_,orientation,pattern,query,direction=min(choices,key=lambda p:(p[0],p[1]))
                return {**base,'reference_source_id':pattern['source_id'],'comparison_orientation':orientation,
                        'measured_features_degrees':query,'reference_limits_degrees':pattern['limits'],'outside_direction':direction,
                        'supported_component':'bilateral knee-bend shortfall relative to every accepted pattern',
                        'status':'reference_knee_bend_suggestion','corrective':True,
                        'candidate_text':'To match this squat reference, try a little more knee bend.'}
            return {**base,'status':'reference_difference_needs_context',
                    'candidate_text':'Your movement differs from this reference; compare the demonstrations before changing it.'}
        _,_,orientation,pattern,query,direction=min(choices,key=lambda p:(p[0],p[1]))
        result={**base,'reference_source_id':pattern['source_id'],'comparison_orientation':orientation,
                'measured_features_degrees':query,'reference_limits_degrees':pattern['limits'],'outside_direction':direction}
        if all(direction[k]==-1 for k in FEATURES[:2]):
            return {**result,'status':'reference_knee_bend_suggestion','corrective':True,
                    'candidate_text':'To match this squat reference, try a little more knee bend.'}
        if all(direction[k]==1 for k in FEATURES[2:]):
            return {**result,'status':'reference_coordination_suggestion','corrective':True,
                    'candidate_text':'Keep your chest lifted as your hips and knees bend together.'}
        if all(v==0 for v in direction.values()):
            return {**result,'status':'reference_range_reinforcement',
                    'candidate_text':'Keep that knee-bend range consistent on your next repetition.'}
        return {**result,'status':'reference_difference_needs_context',
                'candidate_text':'Your movement differs from this reference; compare the demonstrations before changing it.'}
