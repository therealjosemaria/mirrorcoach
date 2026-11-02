"""Evaluate one reserved recording against locked typical-motion banks, no tuning."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import statistics as stats
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.positive_reference import extract_cycle
from mirrorcoach.positive_transfer import ExploratoryTransferMemory
from mirrorcoach.reference import valid_feature_row


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['root','lock','features','world-report','trace','visual-gate','output']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();root=args.root;lock=json.loads(args.lock.read_text())
    if args.output.exists():raise FileExistsError('Preserve evaluation result')
    for name,digest in lock['hashes'].items():
        if sha(root/name)!=digest:raise ValueError('Frozen input/code changed: '+name)
    modelpath=root/'benchmarks/offline-results/DC-035/reproduced/expanded-provisional-memory.json'
    bank=json.loads(modelpath.read_text())['samples'];world=json.loads(args.world_report.read_text())
    rows=json.loads(args.features.read_text());trace=json.loads(args.trace.read_text());gate=json.loads(args.visual_gate.read_text())
    if trace['video_sha256']!=world['contract']['video_sha256'] or gate['video_sha256']!=trace['video_sha256']:raise ValueError('Query identity mismatch')
    if trace['query_feature_sha256']!=sha(args.features):raise ValueError('Feature identity mismatch')
    if trace['motion_model_sha256']!=lock['hashes']['benchmarks/offline-results/DC-019/motion-model.json']:raise ValueError('Phase model changed')
    if len(rows)!=world['frames'] or len(rows)!=trace['frames']:raise ValueError('Frame count mismatch')
    motion=json.loads((root/'benchmarks/offline-results/DC-019/motion-model.json').read_text())
    for key in ('mediapipe','configuration','model_assets'):
        if motion['feature_contract']['extractor'][key]!=world['contract'][key]:raise ValueError('Extractor incompatible')
    context=copy.deepcopy(bank[0]['context']);samples=[];rejected=[]
    for i,record in enumerate(trace['records']):
        if not record['fully_bounded_cycle']:continue
        try:
            cycle=extract_cycle(rows,record['refined_boundaries'],generated_at=record['generated_at'])
        except ValueError as exc:
            rejected.append({'record_index':i,'reason':str(exc)});continue
        cycle.update(id=f'w12-fresh-cycle-{i}',source_id='mmfit-w12',video_sha256=trace['video_sha256'],context=context,
                     role='reserved_evaluation_query_never_fit',quality_provenance='dataset squat interval; no qualified best-practice approval',
                     view_status='reviewed_adequate_demo_view' if gate['required_body_joints_visible'] else 'unknown',
                     view_group=gate['view_description'],participant_id=3,rights_status='permitted_local_reference_analysis')
        if not gate['context_observed_match']:
            cycle['context']={**context,'variation':'unresolved_or_unsupported_observed_context'}
        samples.append(cycle)
    memories={'full_frozen_bank':ExploratoryTransferMemory(bank),
              'mmfit_only_verified_participant_disjoint':ExploratoryTransferMemory([s for s in bank if s['source_id'].startswith('mmfit-')])}
    scored={};parity=0
    for name,memory in memories.items():
        restored=ExploratoryTransferMemory(json.loads(json.dumps(memory.memory.samples)))
        results=[]
        for sample in samples:
            r=memory.describe(sample,lock['metric'])
            if r!=restored.describe(sample,lock['metric']):raise ValueError('Reload mismatch')
            parity+=1
            if r['comparisons']:
                if any(c['reference_source_id']=='mmfit-w12' for c in r['comparisons']):raise ValueError('Query leaked into reference memory')
                # Base class correctly defaults to no person-independence claim;
                # this protocol separately establishes the MMFit-only subset IDs.
            results.append({'id':sample['id'],'sample':sample,'comparison':r})
        distances=[r['comparison']['nearest']['distance_degrees'] for r in results if r['comparison']['comparisons']]
        scored[name]={'reference_cycles':len(memory.memory.samples),'query_cycles':len(results),'scored_cycles':len(distances),
                      'abstained_cycles':len(results)-len(distances),
                      'median_distance_degrees':stats.median(distances) if distances else None,
                      'min_distance_degrees':min(distances) if distances else None,'max_distance_degrees':max(distances) if distances else None,
                      'nearest_source_counts':{source:sum(r['comparison'].get('nearest',{}).get('reference_source_id')==source for r in results) for source in sorted({r['comparison']['nearest']['reference_source_id'] for r in results if r['comparison']['comparisons']})},
                      'participant_claim':'Author-ID-disjoint within MMFit: query3 vs bank1/5/8; no global pose pretraining identity claim' if name.startswith('mmfit_only') else 'Recording-disjoint; Marine identity relationship unverified',
                      'results':results}
    result={'frozen_lock_sha256':sha(args.lock),'bank_sha256':sha(modelpath),'feature_sha256':sha(args.features),'world_report_sha256':sha(args.world_report),
            'trace_sha256':sha(args.trace),'visual_gate_sha256':sha(args.visual_gate),'metric':lock['metric'],
            'query_frames':len(rows),'valid_feature_frames':sum(valid_feature_row(r) for r in rows),
            'fully_bounded_generated_cycles':sum(r['fully_bounded_cycle'] for r in trace['records']),
            'eligible_cycle_samples':len(samples),'rejected_cycles':rejected,'partial_at_stream_end':trace['partial_at_stream_end'],
            'generated_phase_prefix_checks':trace['prefix_checks_passed'],'banks':scored,'reload_checks':parity,
            'threshold_selected':False,'query_added_to_bank':False,'correctness_accuracy':None,'evaluation_role_after_run':'consumed_validation_not_future_untouched_test',
            'limits':'One dataset-labelled squat excerpt; no technique approval, no true joint-angle/phase labels, no statistical correctness calibration or corrective speech. Completed-cycle analysis, not live behavior.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('banks','partial_at_stream_end')},indent=2))
    for name,v in scored.items():print(name,json.dumps({k:x for k,x in v.items() if k!='results'}))

if __name__=='__main__':main()
