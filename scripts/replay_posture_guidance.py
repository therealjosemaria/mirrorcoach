"""Fit/replay a small standing-relative posture guidance research candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.posture_guidance import PostureGuidance,fit_guidance,measure_cycle


def load(path):return json.loads(Path(path).read_text())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verified_inputs(features,components,world):
    rows=load(features);trace=load(components);pose=load(world)
    if trace['video_sha256']!=pose['contract']['video_sha256'] or len(rows)!=pose['frames'] or len(rows)!=len(trace['outputs']):raise ValueError('Source/frame mismatch')
    if trace.get('query_feature_sha256')!=digest(features):raise ValueError('Feature identity mismatch')
    if any(a['seconds']!=b['seconds'] for a,b in zip(rows,trace['outputs'])):raise ValueError('Feature/trace clock mismatch')
    return rows,trace,pose


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='operation',required=True)
    fit=sub.add_parser('fit');fit.add_argument('--manifest',type=Path,required=True);fit.add_argument('--output',type=Path,required=True)
    run=sub.add_parser('replay')
    for name in ('model','features','components','world-report','output'):run.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.operation=='fit':
        sources=[];evidence=[];contract=None
        for source in load(args.manifest)['training_sources']:
            rows,trace,pose=verified_inputs(source['features'],source['components'],source['world_report']);review=load(source['review'])
            accepted=(review.get('form_review',{}).get('status')=='confirmed_whole_clip_judgement' if source['id']=='marine-bodyweight' else review.get('role')=='accepted_reference_development' and review.get('posture')=='accepted_whole_clip')
            if not accepted or review['sha256']!=trace['video_sha256']:raise ValueError('Approved training reference required; evaluation source excluded')
            current={k:pose['contract'][k] for k in ('mediapipe','configuration','model_assets')}
            if contract is not None and contract!=current:raise ValueError('Training extractor mismatch')
            contract=current;measurements=[m for record in trace['records'] if (m:=measure_cycle(rows,record)) is not None]
            sources.append({'id':source['id'],'video_sha256':trace['video_sha256'],'measurements':measurements})
            evidence.append({'source_id':source['id'],'review_sha256':digest(source['review']),'features_sha256':digest(source['features']),'measurements':measurements})
        model=fit_guidance(sources);model['extractor_contract']=contract;model['training_manifest_sha256']=digest(args.manifest)
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(model,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
        args.output.with_suffix('.fit-evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n')
        if args.output.stat().st_size>20000:raise ValueError('Guidance model budget exceeded')
        print(json.dumps({'model_bytes':args.output.stat().st_size,'model_sha256':digest(args.output),'training_cycles':{s['id']:len(s['measurements']) for s in sources}}))
    else:
        model=load(args.model);runtime=PostureGuidance(model);rows,trace,pose=verified_inputs(args.features,args.components,args.world_report)
        for key,value in model['extractor_contract'].items():
            if pose['contract'][key]!=value:raise ValueError('Query extractor mismatch')
        results=[]
        for record in trace['records']:
            measurement=measure_cycle(rows,record)
            prefix=measure_cycle([r for r in rows if r['seconds']<=record['generated_at']],record)
            assert measurement==prefix
            candidate=runtime.suggest(measurement)
            results.append({'generated_at':record['generated_at'],'measurement':measurement,'guidance':candidate,
                            'tempo_seconds':record.get('refined_durations_seconds') if measurement else None})
        report={'title':trace['title'],'video_sha256':trace['video_sha256'],'guidance_model_sha256':digest(args.model),'component_report_sha256':digest(args.components),
                'prefix_checks_passed':True,'corrective_candidates':sum(r['guidance']['corrective'] for r in results),
                'reinforcement_candidates':sum(r['guidance']['status']=='reference_range_reinforcement' for r in results),
                'candidate_texts':[r['guidance']['candidate_text'] for r in results if r['guidance']['candidate_text']],
                'cycles':results,'limits':'Offline draft posture feedback in supplied squat context, not automatic activity recognition. No expert cue-usefulness/safety validation; only listed posture features assessed. No live speech.'}
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print(json.dumps({k:v for k,v in report.items() if k!='cycles'},indent=2))


if __name__=='__main__':main()
