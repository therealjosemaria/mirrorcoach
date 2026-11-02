"""Frozen cached-feature controls for speed/visibility, not new hardware evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import statistics
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.replay_coaching_components import replay
from mirrorcoach.reference import KEYS


def transform(rows,kind,interval):
    result=copy.deepcopy(rows)
    if kind in ('faster','slower'):
        scale=.75 if kind=='faster' else 1.5
        for row in result:row['seconds']*=scale
    elif kind=='confidence_mask':
        for row in result:
            if interval[0]<=row['seconds']<=interval[1]:
                for key in KEYS:row[key.replace('_degrees','_visibility')]=0.
    elif kind=='packet_gap':result=[r for r in result if not interval[0]<=r['seconds']<=interval[1]]
    else:raise ValueError('Unknown fixed robustness condition')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','motion-model','posture-model','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--tempo-model',type=Path)
    args=parser.parse_args();load=lambda p:json.loads(Path(p).read_text())
    motion=load(args.motion_model);posture=load(args.posture_model);tempo=load(args.tempo_model) if args.tempo_model else None;results=[]
    for case in load(args.manifest)['recordings']:
        rows=load(case['features']);baseline=replay(rows,motion,posture,tempo_profile=tempo)
        complete=[r for r in baseline['records'] if r['fully_bounded_cycle']]
        middle=complete[len(complete)//2]['refined_boundaries'];start=middle['descent_start']+.2;interval=(start,start+.5)
        for kind in ('faster','slower','confidence_mask','packet_gap'):
            changed=transform(rows,kind,interval);result=replay(changed,motion,posture,tempo_profile=tempo)
            bounded=[r for r in result['records'] if r['fully_bounded_cycle']]
            prefix=replay(changed[:len(changed)//2],motion,posture,tempo_profile=tempo,finalize=False)
            assert prefix['outputs']==result['outputs'][:len(changed)//2]
            assert prefix['records']==[r for r in result['records'] if r['generated_at']<=changed[len(changed)//2-1]['seconds']]
            summary={'recording':case['id'],'condition':kind,'bounded_cycles':len(bounded),'baseline_bounded_cycles':len(complete),'prefix_checks_passed':True}
            if kind in ('faster','slower'):
                scale=.75 if kind=='faster' else 1.5
                summary['clock_scale']=scale
                summary['matched_order_duration_errors_seconds']={key:statistics.median(abs(b['refined_durations_seconds'][key]-scale*a['refined_durations_seconds'][key]) for a,b in zip(complete,bounded)) if bounded else None for key in ('descent','bottom_hold','ascent','total')}
                summary['matching_limit']='Order-paired errors not valid event matching when counts differ; inspect event structure first.'
            else:
                summary['masked_or_removed_interval_seconds']=list(interval)
                summary['bounded_cycles_crossing_gap']=sum(r['refined_boundaries']['descent_start']<start and r['refined_boundaries']['standing_reached']>interval[1] for r in bounded)
                if kind=='confidence_mask':
                    masked=[r for r in result['outputs'] if start<=r['seconds']<=interval[1]]
                    assert masked
                    summary['all_masked_frames_abstained']=all(r['phase']=='unknown' and r['posture']['distance'] is None for r in masked)
            results.append(summary)
    report={'artifact_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in [('motion',args.motion_model),('posture',args.posture_model),('tempo',args.tempo_model)] if path is not None},'results':results,
            'limits':'Same-source synthetic feature/clock controls, not new independent footage or actual pose inference at altered speed. No correctness/correction probabilities or hardware-latency evidence.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(results,indent=2))


if __name__=='__main__':main()
