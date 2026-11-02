"""Compile verified observation batches with mandatory source-boundary coverage."""
import argparse
import hashlib
import json
from pathlib import Path

from mirrorcoach.contextual_coach import compile_contextual_review
from mirrorcoach.review_evidence import load_verified_pair
from mirrorcoach.actionable_coach import actionable_review


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('assembly','visual-reviews','tempo-target','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--tempo-profile',type=Path,required=True)
    a=parser.parse_args();assembly=json.loads(a.assembly.read_text());target=json.loads(a.tempo_target.read_text());prepared=[]
    for job in assembly['sources']:
        numeric,_=load_verified_pair(job['numeric'],job['trace'])
        if digest(job['numeric'])!=job['numeric_report_sha256'] or digest(job['trace'])!=job['component_trace_sha256']:
            raise ValueError('Batch numeric/trace changed after assembly')
        visual=json.loads((a.visual_reviews/(job['id']+'.json')).read_text());plan=job['evidence_plan'];coverage=job['source_foot_coverage']
        if (digest(job['sheet'])!=visual['sheet_sha256'] or visual['last_input_seconds']!=plan['available_at_seconds']
                or [f['source_frame_index'] for f in visual['frames']]!=plan['frame_indices']):
            raise ValueError('Visual evidence/frame plan mismatch')
        visual['source_foot_coverage']=coverage
        report=compile_contextual_review(numeric,visual,reference_context=job['context'],tempo_target=target)
        report.update(label=job['label'],sheet_sha256=visual['sheet_sha256'],evidence_plan=plan,source_foot_coverage=coverage,
                      vision_model_revision=visual['model_revision'],vision_compute_seconds=sum(visual['inference_seconds'].values()),
                      numeric_report_sha256=job['numeric_report_sha256'])
        report=actionable_review(report,json.loads(a.tempo_profile.read_text()))
        prepared.append((job['id'],report))
    a.output_dir.mkdir(parents=True,exist_ok=True)
    for name,report in prepared:(a.output_dir/(name+'-review.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'compiled':len(prepared),'ready_numeric':sum(r.get('knee_range',{}).get('measurement_status')=='ready' for _,r in prepared),
                      'unsupported_contact':sum(r.get('source_boundary_status')=='unsupported' for _,r in prepared)}))


if __name__=='__main__':main()
