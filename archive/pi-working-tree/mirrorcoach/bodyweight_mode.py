"""Opt-in standard bodyweight context, learned resemblance and grounded setup."""
import copy
import math
from .coaching_session import CoachingSession
from .component_reference import COMPONENTS

MODE='standard_bodyweight_squat'
OBSERVED_CONTEXT={'exercise':'squat','loading':'bodyweight','range_mode':'continuous_complete_cycle','intentional_drill':None}


def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)


def fit_positive_support_policy(rows,*,model_sha256):
    """Observed positive development extent, NOT a correctness acceptance band."""
    spans={}
    for name in COMPONENTS:
        values=[];sources=set()
        for row in rows:
            entry=row['description']['components'][name]
            if entry['comparisons']:
                if any(c['reference_recording_group']==row['source_id'] for c in entry['comparisons']):raise ValueError('Calibration recording leakage')
                values.append(entry['nearest']['distance_native_units']);sources.add(row['source_id'])
        spans[name]={'units':COMPONENTS[name][1],'observed_min':min(values) if values else None,'observed_max':max(values) if values else None,
                     'development_cycles':len(values),'development_recordings':len(sources),
                     'meaning':'positive development residual extent; no probability, safe/correct range or action threshold'}
    return {'schema_version':1,'mode':MODE,'mode_selection':'standard bodyweight selected; no prescribed depth, stance width or tempo',
            'model_sha256':model_sha256,'observed_context':dict(OBSERVED_CONTEXT),'component_spans':spans,
            'confirmations':2,'reminder_seconds':8.,'max_actions':1,'anatomical_action_mapping':'unvalidated_abstain',
            'reference_roles':'accepted and explicit provisional examples retain original quality; no promotion'}


def confirmed_current_clipping(evidence,source,clock):
    if not isinstance(evidence,dict) or evidence.get('kind')!='confirmed_source_clipping_with_current_boundary_points':return False
    if evidence.get('source_video_sha256')!=source or evidence.get('source_visual_review_confirmed') is not True or not evidence.get('confirmation_provenance'):return False
    indices=evidence.get('frame_indices');times=evidence.get('times_seconds');fps=evidence.get('source_fps');visibility=evidence.get('minimum_estimated_visibility')
    if not finite(fps) or fps<=0 or not finite(visibility) or not .6<=visibility<=1:return False
    if not isinstance(indices,list) or not isinstance(times,list) or len(indices)!=len(times) or len(indices)<2 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=len(indices):return False
    return all(finite(t) and 0<=t<=clock and clock-t<=.75 and abs(i/fps-t)<1e-6 for i,t in zip(indices,times))


class BodyweightModeSession:
    def __init__(self,model,policy):
        if policy.get('schema_version')!=1 or policy.get('mode')!=MODE or policy.get('observed_context')!=OBSERVED_CONTEXT or policy.get('confirmations')!=2 or policy.get('reminder_seconds')!=8.:
            raise ValueError('Frozen standard bodyweight policy required')
        for name,span in policy['component_spans'].items():
            if name not in COMPONENTS or span['units']!=COMPONENTS[name][1]:raise ValueError('Policy component units mismatch')
            maximum=span.get('observed_max')
            if maximum is not None and (not finite(maximum) or maximum<0):raise ValueError('Finite descriptive extent required')
        self.model=model;self.policy=copy.deepcopy(policy);self.arbiter=CoachingSession();self.seen=set();self.difference_streaks={}

    def update(self,event):
        source=event.get('source_video_sha256');clock=event.get('last_input_seconds')
        if not isinstance(source,str) or not source or not finite(clock) or clock<0:raise ValueError('Source and finite clock required')
        q=event.get('query',{});cycle=event.get('cycle_id');description=None;outside={};candidates=[];ready=False
        reason='unsupported_or_mismatched_bodyweight_context'
        if event.get('observed_context')==self.policy['observed_context']:
            if q.get('video_sha256')!=source or q.get('id')!=cycle:raise ValueError('Query/event source or cycle identity mismatch')
            generated=event.get('generated_at');end=event.get('evidence_end_seconds');anchors=q.get('anchor_times_seconds',[])
            temporal=all(finite(v) for v in (generated,end)) and 0<=end<=generated<=clock and clock-end<=.75 and bool(anchors) and finite(anchors[-1]) and abs(anchors[-1]-end)<1e-6
            if not temporal:reason='stale_future_or_unaligned_cycle'
            elif event.get('fully_bounded_cycle') is not True:reason='incomplete_cycle'
            elif cycle in self.seen:reason='duplicate_cycle'
            else:
                description=self.model.describe(q)
                components=description.get('components',{})
                ready=bool(components.get('torso_thigh_coordination',{}).get('comparisons'))
                reason='insufficient_supported_body_evidence'
                if ready:
                    reason='reference_resemblance_only_no_form_verdict'
                    for name,entry in components.items():
                        maximum=self.policy['component_spans'][name]['observed_max']
                        if entry['comparisons'] and maximum is not None:
                            distance=entry['nearest']['distance_native_units']
                            if distance>maximum+1e-9:outside[name]={'distance':distance,'observed_development_max':maximum,'units':entry['units'],'nearest_recording':entry['nearest']['reference_recording_group'],'action_mapping':'none_difference_not_fault'}
                    if confirmed_current_clipping(event.get('framing_evidence'),source,clock):
                        candidates=[{'component':'framing','action_id':MODE+':feet_in_view','kind':'setup_instruction','priority':100,
                                     'text':'Get both feet fully in view.','evidence':copy.deepcopy(event['framing_evidence']),
                                     'anatomical_correctness_claim':False}]
                        reason='confirmed_current_framing_candidate'
        next_streaks={k:self.difference_streaks.get(k,0)+1 for k in outside} if ready else {}
        persistent={k:v for k,v in outside.items() if next_streaks[k]>=2}
        if persistent and not candidates:reason='persistent_reference_difference_without_justified_action'
        review={'source_video_sha256':source,'last_input_seconds':clock,'status':'standard_bodyweight_observation' if ready else 'no_squat_coaching',
                'knee_range':{'measurement_status':'ready' if ready else 'unmeasured'},
                'evidence_plan':{'numeric_emitted_at_seconds':event.get('generated_at')} if ready else {},'action_candidates':candidates}
        selected=self.arbiter.update(review)
        if ready:self.seen.add(cycle)
        self.difference_streaks=next_streaks
        return {'cycle_id':cycle,'source_video_sha256':source,'available_at_seconds':clock,'mode':MODE,'decision_reason':reason,
                'reference_description':description,'above_observed_extent':outside,'persistent_unmapped_differences':persistent,
                'difference_streaks':dict(next_streaks),'session':selected,
                'cue_category':'framing_setup' if selected['pt_cues'] else 'abstain','anatomical_action':None,
                'limits':'Standard bodyweight context is supplied evidence, not validated automatic exercise recognition. Positive residual extent is not correct/unsafe. Framing is setup assistance; no anatomy/depth/tempo action inferred. Offline speech occupancy is estimated.'}
