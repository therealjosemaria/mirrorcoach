"""Offline automatic phase proposals from one reviewed squat; not live labels."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.alignment import align,mapped_boundaries,durations

KEYS=('left_knee_degrees','right_knee_degrees','left_hip_degrees','right_hip_degrees')
WEIGHTS=(2.,2.,1.,1.)
EVENTS=('descent_start','bottom_reached','ascent_start','standing_reached')


def vector(row):
    values=[row.get(k) for k in KEYS]
    return None if any(v is None or not math.isfinite(v) for v in values) else tuple(values)


def interpolate(rows,t):
    for a,b in zip(rows,rows[1:]):
        if a['seconds']<=t<=b['seconds']:
            x,y=vector(a),vector(b)
            if x is None or y is None or b['seconds']-a['seconds']>.25:
                raise ValueError('Cannot interpolate across a gap')
            ratio=(t-a['seconds'])/(b['seconds']-a['seconds'])
            return tuple(u+ratio*(v-u) for u,v in zip(x,y))
    raise ValueError('Reference time outside source')


def build_reference(rows,boundaries):
    times=[r['seconds'] for r in rows]
    if not times or any(not math.isfinite(t) for t in times) or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError('Finite increasing timestamps required')
    marks=[boundaries[k] for k in EVENTS]
    if not all(math.isfinite(t) for t in marks) or not (marks[0]<marks[1]<=marks[2]<marks[3]):
        raise ValueError('Ordered reviewed boundaries required')
    template_times=[]
    for t in sorted(set(marks+[t for t in times if marks[0]<=t<=marks[-1]])):
        if not template_times or abs(t-template_times[-1])>1e-9:template_times.append(t)
    poses=[interpolate(rows,t) for t in template_times]
    top=tuple((poses[0][i]+poses[-1][i])/2 for i in range(4))
    bottom=interpolate(rows,(marks[1]+marks[2])/2)
    scales=tuple(max(10.,top[i]-bottom[i]) for i in range(4))
    reference={'times':template_times,'top':top,'scales':scales,'boundaries':boundaries,'weights':WEIGHTS}
    reference['poses']=[normalize(p,reference) for p in poses]
    return reference


def normalize(p,reference):
    return tuple((reference['top'][i]-p[i])/reference['scales'][i] for i in range(4))


def infer(rows,reference):
    groups=[];group=[];last=None
    for row in rows:
        t=row['seconds']
        if not math.isfinite(t) or last is not None and t<=last:raise ValueError('Finite increasing query time required')
        gap=last is not None and t-last>.25;last=t;pose=vector(row)
        if gap or pose is None:
            if group:groups.append(group);group=[]
        if pose is not None:group.append((t,normalize(pose,reference)))
    if group:groups.append(group)
    proposals=[]
    for group in groups:
        progress=[sum(w*x for w,x in zip(WEIGHTS,p))/sum(WEIGHTS) for _,p in group]
        bouts=[];active=None
        for i,p in enumerate(progress):
            if p>=.5 and active is None:active=i
            if p<.5 and active is not None:bouts.append((active,i-1));active=None
        if active is not None:bouts.append((active,len(group)-1))
        centers=[(a+b)//2 for a,b in bouts]
        edges=[0]+[(a+b)//2 for a,b in zip(centers,centers[1:])]+[len(group)-1]
        for k,(a,b) in enumerate(bouts):
            lo,hi=edges[k],edges[k+1];window=group[lo:hi+1]
            peak=max(range(a,b+1),key=lambda i:progress[i])
            complete=any(p<=.12 for p in progress[peak+1:hi+1])
            observed_start=any(p<=.12 for p in progress[lo:a+1])
            template=reference['poses'];min_prefix=1
            if not complete:
                rising=progress[hi]<progress[max(lo,hi-3)]
                phase='ascent_start' if rising else 'bottom_reached'
                end=reference['boundaries']['standing_reached'] if rising else reference['boundaries']['bottom_reached']
                template=[p for t,p in zip(reference['times'],template) if t<end or t==end and not rising]
                min_prefix=next((i+1 for i,t in enumerate(reference['times'][:len(template)]) if t>=reference['boundaries'][phase]),len(template))
            path,score=align(template,[p for _,p in window],partial=not complete,min_prefix=min_prefix)
            marks=mapped_boundaries(reference,[t for t,_ in window],path,include_start=observed_start,include_standing=complete)
            proposals.append({'boundaries':marks,'durations_seconds':durations(marks),'observed_terminal_standing':complete,
                              'fully_bounded_cycle':complete and observed_start,'alignment_mean_squared_distance':score,
                              'status':'automatically_inferred_offline_not_expert_reviewed','window_seconds':[window[0][0],window[-1][0]],
                              'limits':'Hindsight-assisted alignment; query clock preserved. Censored endpoints stay unknown.'})
    return proposals


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--features',type=Path,required=True);parser.add_argument('--review',type=Path,required=True)
    parser.add_argument('--cache-metadata',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    rows=json.loads(args.features.read_text());review=json.loads(args.review.read_text());metadata=json.loads(args.cache_metadata.read_text())
    if review['sha256']!=metadata['contract']['video_sha256']:raise ValueError('Reviewed video identity mismatch')
    reference=build_reference(rows,review['boundaries']);proposals=infer(rows,reference)
    errors={event:None if not proposals or proposals[0]['boundaries'][event] is None else proposals[0]['boundaries'][event]-t for event,t in review['boundaries'].items()}
    available=[abs(v) for v in errors.values() if v is not None]
    report={'title':'Marine Bodyweight Squat — automatic timing proposals','video_sha256':review['sha256'],
            'feature_file_sha256':hashlib.sha256(args.features.read_bytes()).hexdigest(),'reference':reference,'proposals':proposals,
            'first_rep_development_boundary_errors_seconds':errors,'first_rep_development_mae_seconds':sum(available)/len(available) if available else None,
            'limits':'One calibrated recording, no independent timing accuracy or live claim. Expert accepted five reps including cutoff fifth; inferred endpoint may remain censored. No new expert labels.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'proposals':proposals,'development_errors':errors,'mae':report['first_rep_development_mae_seconds']},indent=2))


if __name__=='__main__':main()
