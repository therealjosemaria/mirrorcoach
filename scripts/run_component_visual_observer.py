"""Short local visual queries, with explicit shoe visibility before contact review."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def parse_object(text):
    text=text.strip()
    fence=chr(96)*3
    if text.startswith(fence):text=text.split('\n',1)[1].rsplit(fence,1)[0].strip()
    result=json.loads(text)
    if not isinstance(result,dict):raise ValueError('Object expected')
    return result


def inference_identity(sheet_hash,prompt_hash,runner_hash):
    return {'sheet_sha256':sheet_hash,'prompt_sha256':prompt_hash,'runner_sha256':runner_hash,
            'model_revision':'9c4f5209e57b31f4b9dfba735de3fb983739c9cc'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('model','jobs','prompts','output-dir'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    from mlx_vlm import load,generate
    from mlx_vlm.prompt_utils import apply_chat_template
    prompts=json.loads(args.prompts.read_text());model,processor=load(str(args.model),trust_remote_code=False);args.output_dir.mkdir(parents=True,exist_ok=True)
    for job in json.loads(args.jobs.read_text())['jobs']:
        sheet=Path(job['sheet']);meta=json.loads(sheet.with_suffix('.json').read_text());observations={};raw={};timings={};errors={}
        if hashlib.sha256(sheet.read_bytes()).hexdigest()!=meta['sheet_sha256']:raise ValueError('Sheet identity mismatch')
        output=args.output_dir/(job['id']+'.json')
        identity=inference_identity(meta['sheet_sha256'],hashlib.sha256(args.prompts.read_bytes()).hexdigest(),hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        if output.exists() and json.loads(output.read_text()).get('inference_identity')==identity:
            print(json.dumps({'job':job['id'],'cache_hit':True}),flush=True);continue
        components=('activity','visibility','posture','feet') if 'activity' in prompts else ('visibility','posture','feet')
        for component in components:
            if component in ('posture','feet') and 'activity' in prompts and observations.get('activity',{}).get('state')!='bodyweight_squat':
                observations[component]=({'state':'unclear','observation':'Squat activity not confirmed.','evidence_frames':[]} if component=='posture' else
                    {'position':'unclear','toes':'unclear','image_left_contact':'unclear','image_right_contact':'unclear','same_surface':'unclear','surface_geometry':'unclear','observation':'No squat-specific foot assessment without confirmed activity.'});continue
            if component=='feet' and observations.get('visibility',{}).get('shoes')!='visible':
                observations['feet']={'position':'unclear','toes':'unclear','image_left_contact':'unclear','image_right_contact':'unclear','same_surface':'unclear','surface_geometry':'unclear','observation':'Actual shoes not visible enough for contact assessment.'};continue
            prompt=apply_chat_template(processor,model.config,prompts[component],num_images=1);start=time.perf_counter()
            result=generate(model,processor,prompt,image=[str(sheet)],max_tokens=420,temperature=0.,verbose=False);timings[component]=time.perf_counter()-start;raw[component]=result.text
            try:observations[component]=parse_object(result.text)
            except (ValueError,TypeError) as exc:errors[component]=str(exc)
        report={'job':job['id'],'source_video_sha256':meta['video_sha256'],'sheet_sha256':meta['sheet_sha256'],'last_input_seconds':meta['last_input_seconds'],'frames':meta['frames'],
                'model_revision':'9c4f5209e57b31f4b9dfba735de3fb983739c9cc','prompt_sha256':hashlib.sha256(args.prompts.read_bytes()).hexdigest(),'inference_identity':identity,
                'observations':observations,'raw_outputs':raw,'parse_errors':errors,'inference_seconds':timings,'feet_hidden_control':meta['foot_mask_control'],
                'hidden_control_pass':observations.get('visibility',{}).get('shoes') in ('hidden','unclear') if meta['foot_mask_control'] else None,
                'limits':'Frozen pretrained visual proposals; no independent technique labels, pressure measurement or clinical/safety verdict. Offline batch review, not real-time inference.'}
        output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
