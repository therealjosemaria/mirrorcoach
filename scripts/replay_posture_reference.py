"""Replay accepted-only posture distances with causal phases, not form verdicts."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import KEYS
from evaluate_reference_transfer import replay


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('posture-model','motion-model','features','world-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    model=json.loads(args.posture_model.read_text());motion=json.loads(args.motion_model.read_text())
    world=json.loads(args.world_report.read_text());rows=json.loads(args.features.read_text())
    for name in ('mediapipe','configuration','model_assets'):
        if model['feature_contract'][name]!=world['contract'][name] or motion['feature_contract']['extractor'][name]!=world['contract'][name]:
            raise ValueError('Pose/feature contract mismatch: '+name)
    if len(rows)!=world['frames']:raise ValueError('Frame count mismatch')
    runtime=PostureReference(model);phases=replay(motion,rows);outputs=[];mirror_errors=[]
    began=time.perf_counter()
    for row,phase in zip(rows,phases):
        score=runtime.score(row,phase['phase']);outputs.append({'seconds':row['seconds'],'phase':phase['phase'],**score})
    elapsed=time.perf_counter()-began
    for row,output in zip(rows,outputs):
        mirrored=dict(row)
        for a,b in ((0,1),(2,3)):
            mirrored[KEYS[a]],mirrored[KEYS[b]]=row[KEYS[b]],row[KEYS[a]]
            va,vb=KEYS[a].replace('_degrees','_visibility'),KEYS[b].replace('_degrees','_visibility')
            mirrored[va],mirrored[vb]=row[vb],row[va]
        other=runtime.score(mirrored,output['phase'])
        if output['distance'] is not None and other['distance'] is not None:mirror_errors.append(abs(output['distance']-other['distance']))
        elif output['distance']!=other['distance']:raise AssertionError('Swap visibility mismatch')
    if mirror_errors and max(mirror_errors)>1e-8:raise AssertionError('Feature swap invariance failed')
    summary={}
    for phase in ('standing','descent','bottom_hold','ascent'):
        values=[r['distance'] for r in outputs if r['phase']==phase and r['distance'] is not None]
        summary[phase]={'scored_frames':len(values),'median_distance':statistics.median(values) if values else None,'maximum_distance':max(values) if values else None}
    first=next((i for i,r in enumerate(outputs) if r['phase']=='bottom_hold' and r['distance'] is not None),None)
    sensitivity=None
    if first is not None:
        perturbed=dict(rows[first]);perturbed[KEYS[0]]-=15.
        sensitivity={'base_distance':outputs[first]['distance'],'controlled_knee_angle_minus_15_degrees':runtime.score(perturbed,'bottom_hold')['distance'],
                     'limits':'Synthetic geometry sensitivity, not a labelled exercise fault or accuracy test.'}
    same_source=world['contract']['video_sha256']==model['training']['source_video_sha256']
    report={'title':world['title'],'video_sha256':world['contract']['video_sha256'],
            'posture_model_sha256':hashlib.sha256(args.posture_model.read_bytes()).hexdigest(),
            'evaluation_role':'training_recording_replay' if same_source else 'unreviewed_development_probe',
            'frames':len(rows),'posture_score_wall_seconds_excluding_phase_and_pose':elapsed,
            'maximum_feature_swap_score_difference':max(mirror_errors) if mirror_errors else None,
            'per_phase':summary,'sensitivity_control':sensitivity,'outputs':outputs,
            'limits':'Distances are uncalibrated reference differences, not correctness probabilities. Novel/valid variations and pose error can differ; no corrective cue or safety judgement. Feature swap is not real mirror validation.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='outputs'},indent=2))


if __name__=='__main__':main()
