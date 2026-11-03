"""Cache-identity-checked articulated feature extraction; no model fit/correction."""
import argparse,hashlib,json,platform,resource,sys,time
from pathlib import Path
import numpy as np
from mirrorcoach.articulated_pose import extract_articulated_features


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def validate_output_location(root,output):
    mapping=root/'migration-path-map.json'
    if mapping.exists():
        allowed=Path(json.loads(mapping.read_text())['new_output_root']).resolve()
        if not output.resolve().is_relative_to(allowed):
            raise ValueError('Migrated workspace outputs must stay under runs, never the archive/data link')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    validate_output_location(args.root,args.output_dir)
    if args.output_dir.exists():raise FileExistsError('Preserve prior run')
    args.output_dir.mkdir(parents=True);began=time.perf_counter();summaries=[];transform=0.;extractor=None
    for sid,folder in [('marine-bodyweight','dc006/marine-bodyweight'),('mmfit-w16','dc010/mmfit-w16-world'),('mmfit-w02','dc030/w02-world'),('mmfit-w19','dc030/w19-world')]:
        cache=args.root/'benchmarks/private/offline'/folder/'world-cache.npz';metadata=cache.with_name('world-cache-metadata.json');m=json.loads(metadata.read_text())
        if sha(cache)!=m['cache_sha256']:raise ValueError('Input cache changed')
        contract={k:m['contract'][k] for k in ('mediapipe','configuration','model_assets')}
        if extractor is not None and extractor!=contract:raise ValueError('Incompatible pose extractor')
        extractor=contract
        with np.load(cache,allow_pickle=False) as d:world=d['world'];image=d['image'];times=d['seconds']
        start=time.perf_counter();r=extract_articulated_features(world,image);transform+=time.perf_counter()-start
        arrays={'seconds':times};groups={}
        for name,g in r['groups'].items():
            arrays[name+'__values']=g['values'];arrays[name+'__valid']=g['valid'];arrays[name+'__visibility']=g['minimum_estimated_visibility']
            groups[name]={'usable_frames':int(g['valid'].sum()),'total_frames':len(times),'dimensions':g['values'].shape[1],'units':g['units'],'required_landmark_ids':g['required_landmark_ids'],
                          'unsupported_counts':{k:int((~v).sum()) for k,v in g['support_masks'].items()}}
        for name,value in r['quality_diagnostics'].items():arrays[name]=value
        p=args.output_dir/(sid+'-features.npz');np.savez_compressed(p,**arrays)
        with np.load(p,allow_pickle=False) as saved:
            for key,value in arrays.items():np.testing.assert_allclose(saved[key],value,rtol=0,atol=0,equal_nan=True)
        summaries.append({'source':sid,'video_sha256':m['contract']['video_sha256'],'input_cache_sha256':sha(cache),'input_metadata_sha256':sha(metadata),'frames':len(times),'groups':groups,'output':p.name,'output_sha256':sha(p),'output_bytes':p.stat().st_size})
    report={'schema_version':r['schema_version'],'role':'development_feature_feasibility_not_motion_quality_evaluation','sources':summaries,'frames':sum(s['frames'] for s in summaries),'w12_used':False,'new_pose_extractions':0,'optimizer_runs':0,
            'platform':platform.platform(),'python':platform.python_version(),'numpy':np.__version__,'transform_seconds':transform,'total_seconds':time.perf_counter()-began,'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'representation_limits':r['limits'],'mixed_unit_groups_aggregated':False,'runtime_defaults_changed':False}
    (args.output_dir/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='sources'},indent=2))
    for s in summaries:print(s['source'],{k:g['usable_frames'] for k,g in s['groups'].items()})

if __name__=='__main__':main()
