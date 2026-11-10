"""Two frozen offline Mac base-model generations; no adapters or training."""
import hashlib,importlib.util,json,os,signal,time
from pathlib import Path

HERE=Path(__file__).resolve().parent


def messages_for(paths,prompt):
    return [dict(role='user',content=[*[dict(type='image',image=str(p)) for p in paths],dict(type='text',text=prompt)])]


def main():
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    spec=importlib.util.spec_from_file_location('local_baseline',HERE/'run_local_baseline.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load
    from mlx_vlm import generate
    frozen=json.loads((HERE/'MAC_FALLBACK_FREEZE.json').read_text());inputs=json.loads((HERE/'BASELINE_INPUTS.json').read_text())
    model_path=Path(frozen['model_path']);weights=model_path/'model.safetensors'
    assert hashlib.sha256(weights.read_bytes()).hexdigest()==frozen['parameters_sha256']
    mx.set_memory_limit(4*1024**3);mx.set_cache_limit(128*1024**2);mx.random.seed(42)
    started=time.monotonic();model,processor=load(str(model_path),trust_remote_code=False,local_files_only=True)
    model.freeze();model.eval();assert not tree_flatten(model.trainable_parameters())
    load_seconds=time.monotonic()-started;rows=[];out=HERE/'mac-results';out.mkdir(exist_ok=True)
    def alarm(signum,frame):raise TimeoutError('Frozen generation limit exceeded')
    signal.signal(signal.SIGALRM,alarm)
    for case in inputs['cases']:
        assert len(rows)<frozen['max_generations']
        with (out/(case['id']+'-attempt.json')).open('x') as f:json.dump({'generation_number':len(rows)+1,'case':case['id']},f)
        paths=[Path('/private/tmp/mirrorpt-reuse-evidence-20261110')/f'healthfx-{t:.1f}.png' for t in case['times']]
        prompt=helper.prompt_for(inputs,case,'raw')
        formatted=processor.apply_chat_template(messages_for(paths,prompt),tokenize=False,add_generation_prompt=True)
        signal.setitimer(signal.ITIMER_REAL,frozen['max_runtime_seconds']);t=time.monotonic()
        try:result=generate(model,processor,prompt=formatted,image=list(map(str,paths)),max_tokens=frozen['max_tokens'],temperature=0,verbose=False)
        finally:signal.setitimer(signal.ITIMER_REAL,0)
        row=dict(case_id=case['id'],raw_answer=result.text,answer=helper.parse_answer(result.text),seconds=time.monotonic()-t,
                 model='Existing Qwen3-VL-2B-Instruct MLX4bit base',prompt=prompt,
                 generation_tokens=getattr(result,'generation_tokens',None),prompt_tokens=getattr(result,'prompt_tokens',None))
        rows.append(row);(out/'RESPONSES.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(row),flush=True);mx.clear_cache()
    assert hashlib.sha256(weights.read_bytes()).hexdigest()==frozen['parameters_sha256']
    (out/'SUMMARY.json').write_text(json.dumps(dict(generations=len(rows),training=0,adapters_loaded=False,weights_unchanged=True,load_seconds=load_seconds,
                peak_MLX_bytes=mx.get_peak_memory(),meaning='Mac base-model local sampled-video feasibility; not BioCoach/FitCoachPipe reproduction'),indent=2)+'\n')
if __name__=='__main__':main()
