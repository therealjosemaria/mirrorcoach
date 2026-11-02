"""Pinned local vision-model review of body/foot evidence; offline proposals only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.visual_review import parse_review,feet_unobservable


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('model','jobs','prompt','output-dir'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    from mlx_vlm import load,generate
    from mlx_vlm.prompt_utils import apply_chat_template
    prompt=args.prompt.read_text();began=time.perf_counter();model,processor=load(str(args.model),trust_remote_code=False);load_seconds=time.perf_counter()-began
    args.output_dir.mkdir(parents=True,exist_ok=True);summaries=[]
    for job in json.loads(args.jobs.read_text())['jobs']:
        sheet=Path(job['sheet']);meta=json.loads(sheet.with_suffix('.json').read_text())
        if hashlib.sha256(sheet.read_bytes()).hexdigest()!=meta['sheet_sha256']:raise ValueError('Evidence-sheet hash mismatch')
        formatted=apply_chat_template(processor,model.config,prompt,num_images=1)
        started=time.perf_counter();result=generate(model,processor,formatted,image=[str(sheet)],max_tokens=1000,temperature=0.,verbose=False);wall=time.perf_counter()-started
        raw=result.text;parsed=None;error=None
        try:parsed=parse_review(raw,[f['frame_id'] for f in meta['frames']])
        except (ValueError,KeyError,TypeError) as exc:error=str(exc)
        report={'job':job['id'],'model':'mlx-community/Qwen3-VL-2B-Instruct-4bit','revision':'9c4f5209e57b31f4b9dfba735de3fb983739c9cc',
                'prompt_sha256':hashlib.sha256(args.prompt.read_bytes()).hexdigest(),'sheet_sha256':meta['sheet_sha256'],
                'source_video_sha256':meta['video_sha256'],'last_input_seconds':meta['last_input_seconds'],
                'offline_model_load_seconds':load_seconds,'offline_inference_wall_seconds':wall,
                'prompt_tokens':result.prompt_tokens,'generation_tokens':result.generation_tokens,'peak_memory_gb':result.peak_memory,
                'raw_text':raw,'review':parsed,'parse_error':error,'feet_hidden_control':meta['foot_mask_control'],
                'hidden_feet_control_pass':feet_unobservable(parsed) if parsed and meta['foot_mask_control'] else None,
                'limits':'Frozen pretrained visual-model proposal, not independent expert truth. Offline review after final evidence frame, not real-time camera-to-audible inference. Apparent contact/flatness only; no pressure/ground-plane reconstruction.'}
        (args.output_dir/(job['id']+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        summary={k:v for k,v in report.items() if k not in ('raw_text','review')};summaries.append(summary)
        print(json.dumps({'job':job['id'],'seconds':wall,'parsed':parsed is not None,'hidden_control_pass':report['hidden_feet_control_pass'],'review':parsed,'parse_error':error}),flush=True)
    (args.output_dir/'run-summary.json').write_text(json.dumps(summaries,indent=2)+'\n')


if __name__=='__main__':main()
