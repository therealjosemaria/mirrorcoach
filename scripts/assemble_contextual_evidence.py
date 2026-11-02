"""Verify numeric/trace/cache lineage and prepare only required visual evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from mirrorcoach.review_evidence import load_verified_pair,plan_evidence,select_numeric_measurement,foot_source_coverage
from scripts.run_component_visual_observer import inference_identity


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','prompts','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--reuse-dir',type=Path,action='append',default=[])
    args=parser.parse_args()
    import numpy as np
    sources=json.loads(args.manifest.read_text());validated=[];all_plans={}
    if len({s['id'] for s in sources})!=len(sources):raise ValueError('Distinct job IDs required')
    # Check the complete batch before preprocessing any sheet or invoking a model.
    for source in sources:
        numeric,trace=load_verified_pair(source['numeric'],source['trace'])
        world=Path(source['world']);metadata=json.loads((world/'world-cache-metadata.json').read_text())
        if (metadata['contract']['video_sha256']!=numeric['video_sha256']
                or digest(source['video'])!=numeric['video_sha256']
                or metadata['cache_sha256']!=digest(world/'world-cache.npz')
                or trace['query_feature_sha256']!=digest(world/'world-features.json')):
            raise ValueError('Source/feature/cache identity mismatch')
        with np.load(world/'world-cache.npz',allow_pickle=False) as cache:
            frames=cache['seconds'].tolist()
        planned=plan_evidence(numeric,trace,frames)
        for plan in planned['plans']:
            clock=plan['available_at_seconds'];chosen,status=select_numeric_measurement(numeric['cycles'],clock)
            prefix=[c for c in numeric['cycles'] if c['generated_at']<=clock]
            assert select_numeric_measurement(prefix,clock)==(chosen,status)
            assert status=='ready' and chosen['generated_at']==plan['numeric_emitted_at_seconds']
        all_plans[numeric['video_sha256']]=planned
        index=source.get('plan_index',0)
        if type(index) is not int or not 0<=index<len(planned['plans']):raise ValueError('Available plan index required')
        validated.append((source,planned['plans'][index]))
    cached=[]
    for directory in args.reuse_dir:
        for path in directory.glob('*.json'):
            data=json.loads(path.read_text())
            if 'inference_identity' in data:cached.append((path,data))
    args.output_dir.mkdir(parents=True,exist_ok=True);reviews=args.output_dir/'visual-reviews';reviews.mkdir(exist_ok=True)
    pending=[];manifest=[]
    runner_hash=digest('scripts/run_component_visual_observer.py');prompt_hash=digest(args.prompts)
    for source,plan in validated:
        world=Path(source['world']);sheet=args.output_dir/(source['id']+'-evidence.jpg')
        subprocess.run([sys.executable,'-m','scripts.prepare_squat_visual_review','--video',source['video'],
                        '--cache',str(world/'world-cache.npz'),'--cache-metadata',str(world/'world-cache-metadata.json'),
                        '--times',*map(str,plan['times']),'--output',str(sheet)],check=True,capture_output=True)
        meta=json.loads(sheet.with_suffix('.json').read_text())
        assert [f['seconds'] for f in meta['frames']]==plan['times']
        with np.load(world/'world-cache.npz',allow_pickle=False) as cache:
            coverage=foot_source_coverage(cache['image'][plan['frame_indices']].tolist())
        coverage.update(source_video_sha256=meta['video_sha256'],sheet_sha256=meta['sheet_sha256'],cache_sha256=meta['cache_sha256'])
        meta['emission_time_plan']=plan;sheet.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
        identity=inference_identity(meta['sheet_sha256'],prompt_hash,runner_hash)
        reused=None
        for path,old in cached:
            if old['inference_identity']==identity and old['source_video_sha256']==meta['video_sha256'] and old['frames']==meta['frames']:
                copy=dict(old,job=source['id'],cache_reuse_from=str(path))
                (reviews/(source['id']+'.json')).write_text(json.dumps(copy,indent=2)+'\n');reused=str(path);break
        if reused is None:pending.append({'id':source['id'],'sheet':str(sheet)})
        manifest.append(dict(source,sheet=str(sheet),evidence_plan=plan,reused_visual_report=reused,source_foot_coverage=coverage,
                             numeric_report_sha256=digest(source['numeric']),component_trace_sha256=digest(source['trace'])))
    result={'sources':manifest,'all_cycle_plans':all_plans,'new_vision_jobs':len(pending),'reused_visual_reports':len(manifest)-len(pending),
            'checks':'Every valid numeric cycle ready at its declared evidence frame; prefix selection exact; source/trace/feature/cache hashes verified'}
    (args.output_dir/'assembly.json').write_text(json.dumps(result,indent=2)+'\n')
    (args.output_dir/'vision-jobs.json').write_text(json.dumps({'jobs':pending},indent=2)+'\n')
    print(json.dumps({'new_vision_jobs':len(pending),'reused_visual_reports':result['reused_visual_reports'],
                      'unique_recordings':len(all_plans),'valid_cycle_plans':sum(len(x['plans']) for x in all_plans.values()),
                      'rejected_plans':sum(len(x['rejected']) for x in all_plans.values())}))


if __name__=='__main__':main()
