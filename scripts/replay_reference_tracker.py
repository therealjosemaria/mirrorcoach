"""Causal phase/posture replay from cached features; no new pose inference."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.reference import ReferenceTracker,DirectionalReferenceTracker,KEYS,WEIGHTS


def replay(rows,reference,settle=None):
    tracker=ReferenceTracker(reference) if settle is None else DirectionalReferenceTracker(reference,top_settle_seconds=settle)
    return [tracker.update(row) for row in rows]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--features',type=Path,required=True);parser.add_argument('--alignment',type=Path,required=True)
    parser.add_argument('--review',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--directional',action='store_true')
    args=parser.parse_args()
    rows=json.loads(args.features.read_text());alignment=json.loads(args.alignment.read_text());review=json.loads(args.review.read_text())
    if alignment['video_sha256']!=review['sha256']:raise ValueError('Reference/review identity mismatch')
    reference=alignment['reference'];settle=None
    if args.directional:
        eligible=[]
        for row in rows:
            if review['boundaries']['ascent_start']<=row['seconds']<=review['boundaries']['standing_reached']:
                p=sum(w*(reference['top'][i]-row[k])/reference['scales'][i] for i,(k,w) in enumerate(zip(KEYS,WEIGHTS)))/sum(WEIGHTS)
                if p<=.08:eligible.append(row['seconds'])
        if not eligible:raise ValueError('Reviewed reference lacks an observable top-settling interval')
        settle=review['boundaries']['standing_reached']-min(eligible)
    began=time.perf_counter();outputs=replay(rows,reference,settle);elapsed=time.perf_counter()-began
    for length in (1,len(rows)//3,len(rows)//2,len(rows)-1):
        if replay(rows[:length],reference,settle)!=outputs[:length]:raise AssertionError('Future-dependent output')
    events=[];previous=None
    for row in outputs:
        if row['phase']!=previous:events.append({'detected_at':row['seconds'],'phase':row['phase'],'generation':row['generation']})
        previous=row['phase']
    first={};ascent_seen=False
    names={'descent':'descent_start','bottom_hold':'bottom_reached','ascent':'ascent_start'}
    for event in events:
        phase=event['phase']
        if phase in names and names[phase] not in first:first[names[phase]]=event['detected_at']
        if phase=='ascent':ascent_seen=True
        if phase=='standing' and ascent_seen:first['standing_reached']=event['detected_at'];break
    errors={key:None if key not in first else first[key]-value for key,value in review['boundaries'].items()}
    values=[abs(v) for v in errors.values() if v is not None]
    report={'title':'Marine Bodyweight Squat — causal phase/posture replay','video_sha256':review['sha256'],
            'tracker':'directional_reference' if args.directional else 'cyclic_dtw','fitted_top_settle_seconds':settle,
            'frames':len(rows),'causal_replay_wall_seconds_excluding_pose_extraction':elapsed,
            'prefix_checks_passed':True,'events':events,'first_rep_development_errors_seconds':errors,
            'first_rep_development_mae_seconds':sum(values)/len(values) if values else None,
            'all_four_events_present':len(values)==4,'outputs':outputs,
            'limits':'Reference from the same development recording; not independent accuracy. Current-frame geometry residual is not a form verdict. Event times are actual detection timestamps, not backdated or capture-to-speech latency.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='outputs'},indent=2))


if __name__=='__main__':main()
