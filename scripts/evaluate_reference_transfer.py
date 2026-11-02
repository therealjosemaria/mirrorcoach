"""Replay a frozen reference on a different recording, without target refitting."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.reference import DirectionalReferenceTracker,KEYS


def validate_contract(model,query):
    if model['feature_contract']['keys']!=list(KEYS):raise ValueError('Feature key/order mismatch')
    reference=model['feature_contract']['extractor'];target=query['contract']
    for name in ('mediapipe','configuration','model_assets'):
        if reference[name]!=target[name]:raise ValueError('Extractor mismatch: '+name)
    if reference['video_sha256']==target['video_sha256']:
        raise ValueError('Transfer evaluation requires a different source recording')


def replay(model,rows):
    tracker=DirectionalReferenceTracker(model['reference'],top_settle_seconds=model['top_settle_seconds'],**model.get('segmentation',{}))
    return [tracker.update(row) for row in rows]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('model','features','query-report','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--role',choices=('development','unseen_recording_probe'),default='development')
    args=parser.parse_args()
    model=json.loads(args.model.read_text());query=json.loads(args.query_report.read_text());rows=json.loads(args.features.read_text())
    validate_contract(model,query)
    if len(rows)!=query['frames']:raise ValueError('Query feature/report frame mismatch')
    began=time.perf_counter();outputs=replay(model,rows);elapsed=time.perf_counter()-began
    for end in (1,len(rows)//3,len(rows)//2,len(rows)-1):
        if replay(model,rows[:end])!=outputs[:end]:raise AssertionError('Future-dependent transfer output')
    events=[];previous=None;ordered=[];completed=0
    for row in outputs:
        phase=row['phase']
        if phase!=previous:
            events.append({'seconds':row['seconds'],'phase':phase})
            if phase=='unknown':ordered=[]
            elif phase=='descent':ordered=['descent']
            elif phase=='bottom_hold' and ordered==['descent']:ordered.append(phase)
            elif phase=='ascent' and ordered==['descent','bottom_hold']:ordered.append(phase)
            elif phase=='standing' and ordered==['descent','bottom_hold','ascent']:completed+=1;ordered=[]
        previous=phase
    summary={}
    for phase in ('standing','descent','bottom_hold','ascent','unknown'):
        values=[r for r in outputs if r['phase']==phase]
        residuals=[sum(abs(v) for v in r['signed_angle_residual_degrees'].values())/4 for r in values if 'signed_angle_residual_degrees' in r]
        summary[phase]={'frames':len(values),'median_absolute_angle_residual_degrees':statistics.median(residuals) if residuals else None}
    report={'title':query['title'],'reference_video_sha256':model['feature_contract']['extractor']['video_sha256'],
            'evaluation_role':args.role,
            'query_video_sha256':query['contract']['video_sha256'],'model_sha256':hashlib.sha256(args.model.read_bytes()).hexdigest(),
            'query_feature_sha256':hashlib.sha256(args.features.read_bytes()).hexdigest(),'frozen_model':True,
            'frames':len(rows),'prefix_checks_passed':True,'replay_wall_seconds_excluding_pose_extraction':elapsed,
            'ordered_phase_cycles':completed,'events':events,'per_phase':summary,'outputs':outputs,
            'limits':('Query has guided development; not an independent held-out result. ' if args.role=='development' else 'Unseen-recording probe for this fixed artifact; person identity/splits not formally audited. ')+
            'Reference parameters not refitted by replay. Exercise/count labels do not establish form or exact timing; no correctness probabilities or posture ground truth.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='outputs'},indent=2))


if __name__=='__main__':main()
