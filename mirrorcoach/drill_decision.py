"""Opt-in selected-drill timing decisions; no anatomical or normality verdict."""
import copy
import math
from .coaching_session import CoachingSession
from .tempo_reference import valid_durations

PHASES=('descent','bottom_hold','ascent')
CONTEXT={'exercise':'squat','loading':'bodyweight','range_mode':'continuous_complete_cycle'}
TEXT={('descent','short'):'For this drill, lower more slowly.',
      ('descent','long'):'For this drill, lower a little quicker.',
      ('bottom_hold','short'):'For this drill, pause longer at the bottom.',
      ('bottom_hold','long'):'For this drill, start rising sooner.',
      ('ascent','short'):'For this drill, rise more slowly.',
      ('ascent','long'):'For this drill, rise a little quicker.'}


def finite(value):return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)


def validate_drill(drill):
    if drill is None:return
    if not isinstance(drill,dict) or not drill.get('id') or not drill.get('selection_provenance') or drill.get('explicitly_selected') is not True:
        raise ValueError('Explicit drill identity and selection provenance required')
    if drill.get('context')!=CONTEXT:raise ValueError('Only supported bodyweight complete-cycle timing drills accepted')
    targets=drill.get('phase_bands_seconds')
    if not isinstance(targets,dict) or not targets or set(targets)-set(PHASES):raise ValueError('Explicit supported phase targets required')
    for band in targets.values():
        if not isinstance(band,list) or len(band)!=2 or not all(finite(v) for v in band) or not 0<=band[0]<band[1]:
            raise ValueError('Finite ordered nonnegative phase bands required')


def compile_drill_review(event,drill):
    """No reference distance is consumed: observable timing + explicit intent only."""
    source=event.get('source_video_sha256');clock=event.get('last_input_seconds')
    if not isinstance(source,str) or not source or not finite(clock) or clock<0:raise ValueError('Source and finite event clock required')
    review={'source_video_sha256':source,'last_input_seconds':clock,'evidence_plan':{},
            'knee_range':{'measurement_status':'unmeasured'},'action_candidates':[],
            'status':'no_squat_coaching','decision_reason':'no_selected_drill','phase_evidence':{}}
    if drill is None:return review
    if event.get('context')!=drill['context']:
        review['decision_reason']='unsupported_or_mismatched_context';return review
    if event.get('activity_support') not in ('dataset_interval_and_visual_context','reviewed_source_context','synthetic_fixture'):
        review['decision_reason']='unsupported_activity_evidence';return review
    if not event.get('cycle_id') or event.get('fully_bounded_cycle') is not True:
        review['decision_reason']='incomplete_cycle';return review
    emitted=event.get('generated_at');end=event.get('evidence_end_seconds');fps=event.get('source_fps');visibility=event.get('minimum_anchor_visibility')
    if not all(finite(v) for v in (emitted,end,fps,visibility)) or fps<=0 or not .6<=visibility<=1:
        review['decision_reason']='unsupported_feature_confidence';return review
    if not 0<=end<=emitted<=clock or clock-end>.75:
        review['decision_reason']='stale_or_future_evidence';return review
    if event.get('feature_cycle_status')!='valid_complete_fresh_gap_checked':
        review['decision_reason']='unsupported_feature_cycle';return review
    causal=event.get('causal_durations_seconds');refined=event.get('refined_durations_seconds')
    if not valid_durations(causal) or not valid_durations(refined):
        review['decision_reason']='incomplete_or_invalid_timing';return review
    allowance=2/fps
    candidates=[]
    for phase in PHASES:
        if phase not in drill['phase_bands_seconds']:continue
        low,high=drill['phase_bands_seconds'][phase]
        observed_low=max(0,min(causal[phase],refined[phase])-allowance)
        observed_high=max(causal[phase],refined[phase])+allowance
        direction='short' if observed_high<low else 'long' if observed_low>high else None
        review['phase_evidence'][phase]={'causal_seconds':causal[phase],'refined_seconds':refined[phase],
            'algorithm_agreement_envelope_seconds':[observed_low,observed_high],'selected_target_seconds':[low,high],
            'direction':direction,'uncertainty_status':'two_estimators_plus_two_frames_not_calibrated_error_bounds'}
        if direction:
            candidates.append({'component':'selected_drill_timing','action_id':f'{drill["id"]}:{phase}:{direction}',
                               'text':TEXT[phase,direction],'priority':80-PHASES.index(phase),
                               'kind':'reference_pace_adjustment','evidence':copy.deepcopy(review['phase_evidence'][phase]),
                               'intent_source':drill['selection_provenance'],'anatomical_correctness_claim':False})
    review.update(status='selected_drill_timing_evidence',knee_range={'measurement_status':'ready'},
                  evidence_plan={'numeric_emitted_at_seconds':emitted},action_candidates=candidates,
                  decision_reason='persistent_action_candidate' if candidates else 'no_unambiguous_target_departure')
    return review


class DrillDecisionSession:
    """Offline event policy using existing confirmation, cooldown and speech arbiter."""
    def __init__(self,drill=None):
        validate_drill(drill);self.drill=copy.deepcopy(drill);self.session=CoachingSession();self.seen=set()

    def update(self,event):
        review=compile_drill_review(event,self.drill)
        ready=review['knee_range']['measurement_status']=='ready';cycle=event.get('cycle_id')
        if ready and cycle in self.seen:
            review.update(status='no_squat_coaching',knee_range={'measurement_status':'unmeasured'},
                          action_candidates=[],decision_reason='duplicate_cycle')
            ready=False
        result=self.session.update(review)
        if ready:self.seen.add(cycle)
        return {'source_video_sha256':review['source_video_sha256'],'available_at_seconds':review['last_input_seconds'],
                'cycle_id':cycle,'selected_drill':self.drill['id'] if self.drill else None,
                'decision_reason':review['decision_reason'],'phase_evidence':review['phase_evidence'],
                'action_candidates':review['action_candidates'],'session':result,
                'status':'selected_drill_adjustment' if result['pt_cues'] else 'no_supported_new_action',
                'anatomical_correctness_claim':False,
                'limits':'Explicit drill timing only; generated phase uncertainty not calibrated. No normality-to-fault inference, pressure/load diagnosis or learned-coach accuracy. Offline speech occupancy is estimated.'}
