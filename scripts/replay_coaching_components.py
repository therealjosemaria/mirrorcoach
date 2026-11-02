"""Combine posture distances and causal post-rep tempo; no correctness speech."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import DirectionalReferenceTracker
from mirrorcoach.tempo import CausalTempoTracker
from mirrorcoach.alignment import durations
from mirrorcoach.tempo_reference import TempoReference
from mirrorcoach.posture_guidance import PostureGuidance,measure_cycle


def replay(rows,motion_model,posture_model,*,finalize=True,tempo_profile=None,guidance_profile=None):
    phase_model=DirectionalReferenceTracker(motion_model['reference'],top_settle_seconds=motion_model['top_settle_seconds'],**motion_model.get('segmentation',{}))
    posture=PostureReference(posture_model);tempo=CausalTempoTracker(motion_model['reference'])
    outputs=[];records=[];past=[]
    target=durations(motion_model['reference']['boundaries'])
    tempo_reference=TempoReference(tempo_profile) if tempo_profile else None
    guidance=PostureGuidance(guidance_profile) if guidance_profile else None
    for row in rows:
        phase=phase_model.update(row);score=posture.score(row,phase['phase'])
        outputs.append({'seconds':row['seconds'],'phase':phase['phase'],'posture':score})
        past.append(row);past=[r for r in past if r['seconds']>=row['seconds']-31.]
        result=tempo.update(row,phase)
        if result:
            if result['fully_bounded_cycle']:
                marks=result['refined_boundaries'];values=[]
                for observed in past:
                    t=observed['seconds']
                    if not marks['descent_start']<=t<=marks['standing_reached']:continue
                    p='descent' if t<marks['bottom_reached'] else 'bottom_hold' if t<marks['ascent_start'] else 'ascent' if t<marks['standing_reached'] else 'standing'
                    distance=posture.score(observed,p)['distance']
                    if distance is not None:values.append(distance)
                result['posture_reference_distance_summary']={'median':statistics.median(values) if values else None,'maximum':max(values) if values else None,'status':'uncalibrated_difference_not_form_judgement'}
                result['tempo_ratio_to_reviewed_reference']={key:None if not target[key] else result['refined_durations_seconds'][key]/target[key] for key in target}
                if tempo_reference:result['accepted_tempo_comparison']=tempo_reference.describe(result['refined_durations_seconds'])
                if guidance:result['posture_guidance_draft']=guidance.suggest(measure_cycle(past,result))
            records.append(result)
    partial=tempo.finish() if finalize else None
    return {'outputs':outputs,'records':records,'partial_at_stream_end':partial}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('motion-model','posture-model','features','world-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--review',type=Path)
    parser.add_argument('--tempo-model',type=Path)
    parser.add_argument('--guidance-model',type=Path)
    parser.add_argument('--role',choices=('development','reserved_recording_probe','known_recording_followup','same_source_transform_probe','training_recording_replay'))
    args=parser.parse_args()
    motion=json.loads(args.motion_model.read_text());posture=json.loads(args.posture_model.read_text())
    rows=json.loads(args.features.read_text());world=json.loads(args.world_report.read_text())
    if len(rows)!=world['frames']:raise ValueError('Feature/report frame mismatch')
    for key in ('mediapipe','configuration','model_assets'):
        if motion['feature_contract']['extractor'][key]!=world['contract'][key] or posture['feature_contract'][key]!=world['contract'][key]:raise ValueError('Feature contract mismatch')
    tempo_profile=json.loads(args.tempo_model.read_text()) if args.tempo_model else None
    guidance_profile=json.loads(args.guidance_model.read_text()) if args.guidance_model else None
    if guidance_profile:
        for key,value in guidance_profile['extractor_contract'].items():
            if world['contract'][key]!=value:raise ValueError('Guidance feature contract mismatch')
    if tempo_profile and tempo_profile.get('training_provenance',{}).get('motion_model_sha256') not in (None,hashlib.sha256(args.motion_model.read_bytes()).hexdigest()):
        raise ValueError('Tempo profile was fitted with a different motion estimator')
    began=time.perf_counter();result=replay(rows,motion,posture,tempo_profile=tempo_profile,guidance_profile=guidance_profile);elapsed=time.perf_counter()-began
    for end in (len(rows)//3,len(rows)//2,len(rows)-1):
        prefix=replay(rows[:end],motion,posture,finalize=False,tempo_profile=tempo_profile,guidance_profile=guidance_profile)
        assert prefix['outputs']==result['outputs'][:end]
        assert prefix['records']==[r for r in result['records'] if r['generated_at']<=rows[end-1]['seconds']]
    completed=[r for r in result['records'] if r['fully_bounded_cycle']]
    errors=None
    if args.review:
        review=json.loads(args.review.read_text())
        if review['sha256']!=world['contract']['video_sha256']:raise ValueError('Review/query identity mismatch')
        errors={key:completed[0]['refined_boundaries'][key]-value for key,value in review['boundaries'].items()} if completed else None
    report={'title':world['title'],'video_sha256':world['contract']['video_sha256'],
            'query_feature_sha256':hashlib.sha256(args.features.read_bytes()).hexdigest(),
            'input_transform':world['contract'].get('input_transform','identity'),
            'evaluation_role':args.role or ('training_recording_replay' if world['contract']['video_sha256']==posture['training']['source_video_sha256'] else 'development'),
            'motion_model_sha256':hashlib.sha256(args.motion_model.read_bytes()).hexdigest(),
            'posture_model_sha256':hashlib.sha256(args.posture_model.read_bytes()).hexdigest(),
            'tempo_model_sha256':hashlib.sha256(args.tempo_model.read_bytes()).hexdigest() if args.tempo_model else None,
            'guidance_model_sha256':hashlib.sha256(args.guidance_model.read_bytes()).hexdigest() if args.guidance_model else None,
            'frames':len(rows),'completed_bounded_cycles':len(completed),'prefix_checks_passed':True,
            'combined_component_wall_seconds_excluding_pose_extraction':elapsed,
            'first_rep_development_refined_errors_seconds':errors,
            'first_rep_development_refined_mae_seconds':sum(abs(v) for v in errors.values())/len(errors) if errors else None,
            **result,'limits':'Past-only post-rep summaries, not instantaneous phase truth or capture-to-audible latency. Posture distances/tempo ratios are uncalibrated research outputs, not correct/incorrect judgements. See evaluation role; no technique-quality accuracy without independent labels.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('outputs',)},indent=2))


if __name__=='__main__':main()
