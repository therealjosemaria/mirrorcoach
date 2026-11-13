"""Unchanged FP16 VideoChat3 observers on a different frozen source."""
import json,signal,sys,time,hashlib,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'research/activity-intent-2026-11-12'),str(ROOT/'research/activity-full-panel-2026-11-12'),
             str(ROOT/'research/xclip-videochat-followup-2026-11-12'),str(ROOT/'research/activity-partial-descent-check-2026-11-13')]
from intent import make_input,sha
import vc3_probe as vc
from frame_input import split_sdpa
from mps_rope import install
from recheck import UprightRecheck,lower_body_roi
def save(name,x):
    with (HERE/name).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def parse(text,limit=False):
    m=re.fullmatch(r'\s*([ABCD])\s*[.]*\s*',text)
    return m.group(1) if m and not limit else 'invalid'
def main():
    settings=json.loads((HERE/'SETTINGS.json').read_text());manifest=json.loads((HERE/'INPUTS.json').read_text())
    assert sha(HERE/'INPUTS.json')==json.loads((HERE/'INPUTS.sha.json').read_text())['sha256']
    assert manifest['settings_sha256']==sha(HERE/'SETTINGS.json')
    vc.offline()
    import numpy as np,torch
    from transformers import AutoConfig,AutoModelForCausalLM
    assert torch.backends.mps.is_available();torch.set_num_threads(4);torch.mps.set_per_process_memory_fraction(1.)
    for n,m in json.loads((ROOT/'research/xclip-videochat-followup-2026-11-12/VIDEOCHAT_DOWNLOAD.json').read_text())['files'].items():
        if n.endswith('.safetensors'):assert sha(vc.OFFICIAL/n)==m['sha256']
    entry=manifest['caches']['washington'];assert sha(entry['file'])==entry['sha256']
    with np.load(entry['file']) as cache:frames=dict(zip(map(int,cache['indices']),cache['frames']))
    proc=vc.processor();cfg=AutoConfig.from_pretrained(vc.OFFICIAL,local_files_only=True,trust_remote_code=True)
    cfg.vision_config.attn_impl='sdpa';cfg.text_config._attn_implementation='sdpa'
    t=time.perf_counter();model,info=AutoModelForCausalLM.from_pretrained(vc.OFFICIAL,config=cfg,
        torch_dtype=torch.float16,device_map={'':'mps'},low_cpu_mem_usage=True,trust_remote_code=True,
        local_files_only=True,use_safetensors=True,attn_implementation='sdpa',output_loading_info=True)
    assert not any(info.values()),info
    model.eval().requires_grad_(False);vc.limit_rope(model);install(model)
    sys.modules[type(model).__module__].VL_VISION_ATTENTION_FUNCTIONS['sdpa']=split_sdpa
    assert {p.dtype for p in model.parameters()}=={torch.float16} and not any(p.requires_grad for p in model.parameters())
    torch.mps.synchronize();load=time.perf_counter()-t
    save('ACTIVITY_LOAD.json',dict(seconds=load,device='MPS',precision='unquantized_FP16',weights_frozen=True))
    print('LOADED',round(load,3),flush=True)
    def timeout(*a):raise TimeoutError('Frozen generation timeout')
    signal.signal(signal.SIGALRM,timeout);count=0;selector=UprightRecheck();started=time.perf_counter()
    with (HERE/'ACTIVITY_CALLS.jsonl').open('x') as ledger,(HERE/'ACTIVITY.jsonl').open('x') as out:
        def call(case,roi,prompt,role):
            nonlocal count
            count+=1;assert count<=72 and time.perf_counter()-started<1800
            ledger.write(json.dumps(dict(call=count,case_id=case['case_id'],role=role,roi=roi))+'\n');ledger.flush()
            t=time.perf_counter();x,y,x1,y1=roi;image=frames[case['native_indices'][0]][y:y1,x:x1]
            inputs=make_input(proc,[image],case['native_indices'],entry['fps'],case['end'],prompt,settings['max_pixels'])
            assert len(inputs['image_grid_thw'])==1
            inputs=inputs.to(device='mps',dtype=torch.float16);torch.mps.synchronize();forward=time.perf_counter()
            signal.setitimer(signal.ITIMER_REAL,settings['generation_timeout_seconds'])
            try:
                with torch.no_grad():result=model.generate(**inputs,max_new_tokens=8,do_sample=False,temperature=1.,top_p=1.,top_k=0,use_cache=True)
                torch.mps.synchronize()
            finally:signal.setitimer(signal.ITIMER_REAL,0)
            ft=time.perf_counter()-forward;tokens=result[0,inputs['input_ids'].shape[1]:].cpu().tolist();text=proc.tokenizer.decode(tokens,skip_special_tokens=True)
            row=dict(role=role,text=text,prediction=parse(text,len(tokens)>=8),output_token_ids=tokens,processing_seconds=time.perf_counter()-t,forward_seconds=ft,roi=roi)
            del inputs,result;torch.mps.empty_cache()
            return row
        for case in manifest['cases']:
            primary=call(case,case['roi'],settings['prompt_by_source']['washington'],'primary');passes=[primary]
            selected=selector.observe(primary['prediction'],case['box'],case['end']);effective=primary
            if selected:
                visibility=call(case,case['roi'],settings['visibility_prompt'],'feet_visibility');passes.append(visibility)
                if visibility['prediction']=='A':
                    focused=call(case,lower_body_roi(case['roi']),settings['prompt_by_source']['washington'],'lower_body');passes.append(focused);effective=focused
            row=dict(case_id=case['case_id'],end=case['end'],prediction=effective['prediction'],text=effective['text'],
                native_indices=case['native_indices'],native_time=case['native_indices'][0]/entry['fps'],
                processing_seconds=sum(p['processing_seconds'] for p in passes)+case['detector_seconds'],
                detector_seconds=case['detector_seconds'],passes=passes,recheck_selected=selected)
            out.write(json.dumps(row,allow_nan=False)+'\n');out.flush()
            print(case['case_id'],[p['text'] for p in passes],round(row['processing_seconds'],3),flush=True)
    save('ACTIVITY_RUN.json',dict(calls=count,observations=len(manifest['cases']),elapsed_seconds=time.perf_counter()-started,load_seconds=load,training_steps=0,cloud_calls=0))
if __name__=='__main__':main()
