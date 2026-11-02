"""Activity-evidenced offline squat review and explicit reference-tempo wording."""
import math

from .multicomponent_coach import compile_review
from .tempo_reference import valid_durations


def tempo_guidance(observed,target):
    if not valid_durations(observed) or not valid_durations(target['durations_seconds']):
        raise ValueError('Complete finite durations required')
    reference=target['durations_seconds']
    return {'component':'tempo','text':f"That was about {observed['descent']:.1f} seconds down and {observed['ascent']:.1f} up. For the Marine pace, aim for {reference['descent']:.1f} seconds down and {reference['ascent']:.1f} up.",
            'evidence':'Inferred repetition timing compared with the explicitly selected Marine first-repetition target',
            'observed_seconds':dict(observed),'target_seconds':dict(reference),'target_source_id':target['clip_id'],
            'phase_ratios_to_target':{k:observed[k]/reference[k] if reference[k]>0 else None for k in reference},
            'limits':'Selected pace target, not a universal correct speed. Observed phase boundaries are estimates.'}


def compile_contextual_review(numeric,visual,*,reference_context,tempo_target):
    if reference_context not in ('marine_full_squat','cdc_half_squat','unsupported_activity'):
        raise ValueError('Explicit reference context required')
    if numeric['video_sha256']!=visual['source_video_sha256']:
        raise ValueError('Numeric/visual source mismatch')
    if visual.get('parse_errors'):raise ValueError('Visual parsing errors')
    activity=visual['observations'].get('activity',{})
    if activity.get('state') not in ('bodyweight_squat','other_activity','unclear'):
        raise ValueError('Activity evidence required')
    evidence=activity.get('evidence_frames')
    if not isinstance(evidence,list) or not evidence or any(type(i) is not int or i not in (1,2,3) for i in evidence):
        raise ValueError('Activity evidence must identify supplied frames')
    last=visual['last_input_seconds']
    if isinstance(last,bool) or not isinstance(last,(int,float)) or not math.isfinite(last) or last<0:
        raise ValueError('Finite nonnegative evidence time required')
    if activity['state']!='bodyweight_squat' or reference_context=='unsupported_activity':
        return {'source_video_sha256':numeric['video_sha256'],'last_input_seconds':last,'review_mode':'offline_retrospective',
                'activity':activity,'reference_context':reference_context,'status':'no_squat_coaching','pt_cues':[],'narration':'',
                'limits':'Activity proposal on three selected frames, not validated continuous recognition.'}
    if reference_context=='cdc_half_squat':
        # The accepted half-squat is not a shortfall against a full-squat target.
        r=compile_review(dict(numeric,cycles=[]),visual)
        r['knee_range']['state']='separate_half_squat_context_not_compared'
        r['pt_cues'][0]={'component':'knee_range','text':'For this half-squat, keep the movement controlled and use your arms for balance.',
                          'evidence':'Separate user-accepted CDC half-squat context; no Marine depth comparison'}
    else:r=compile_review(numeric,visual)
    r.update(activity=activity,reference_context=reference_context,status='experimental_component_coaching')
    observed=r['knee_range'].get('tempo_seconds')
    if observed is not None:
        if tempo_target.get('clip_id')!='marine-bodyweight' or tempo_target.get('status')!='reviewed_first_repetition_only':
            raise ValueError('Reviewed Marine target required')
        r['pt_cues'].append(tempo_guidance(observed,tempo_target))
    r['narration']=' '.join(c['text'] for c in r['pt_cues'])
    r['limits']+=' Activity is a model proposal, not an independent label. Reference context is explicitly supplied, not automatically recognized squat variation.'
    return r
