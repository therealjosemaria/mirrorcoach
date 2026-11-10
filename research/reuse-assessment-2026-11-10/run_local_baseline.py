"""Bounded local-only sampled-video VLM comparison; no model fitting/network."""
import argparse,json,os,re,signal,subprocess,time,threading
from pathlib import Path


def parse_answer(raw):
    decoder=json.JSONDecoder()
    for m in re.finditer(r'\{',raw):
        try:d,end=decoder.raw_decode(raw[m.start():])
        except ValueError:continue
        if isinstance(d,dict) and set(('activity','speak','cue'))<=set(d):
            if d['activity'] not in ('standing','squatting','other','unclear') or type(d['speak']) is not bool:return None
            if d['cue'] is not None and not isinstance(d['cue'],str):return None
            return d
    return None


def prompt_for(inputs,case,mode):
    if mode not in ('raw','hybrid'):raise ValueError('Known comparison mode required')
    prompt=inputs['prompts']['raw']
    if mode=='hybrid':prompt+=inputs['prompts']['hybrid_suffix']+json.dumps(inputs['hybrid_evidence'][case['id']])
    return prompt


def bounded_command(command,seconds):
    if seconds<=0:raise ValueError('Positive timeout required')
    started=time.monotonic()
    p=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    timed_out=False;peak_rss=0;done=threading.Event()
    def sample():
        nonlocal peak_rss
        while not done.is_set():
            try:
                text=Path(f'/proc/{p.pid}/status').read_text()
                match=re.search(r'^VmHWM:\s*(\d+)',text,re.MULTILINE)
                if match:peak_rss=max(peak_rss,int(match.group(1)))
            except (FileNotFoundError,ProcessLookupError):pass
            done.wait(.05)
    monitor=threading.Thread(target=sample,daemon=True);monitor.start()
    try:stdout,stderr=p.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        timed_out=True;os.killpg(p.pid,signal.SIGTERM)
        try:stdout,stderr=p.communicate(timeout=3)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);stdout,stderr=p.communicate()
    done.set();monitor.join(timeout=1)
    return dict(returncode=p.returncode,stdout=stdout,stderr=stderr,timed_out=timed_out,wall_seconds=time.monotonic()-started,peak_RSS_KiB=peak_rss or None,RSS_method='sampled Linux process VmHWM; no GNU time dependency')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--task-root',type=Path,required=True);parser.add_argument('--run-id',default='results');args=parser.parse_args()
    root=args.task_root;inputs=json.loads((root/'BASELINE_INPUTS.json').read_text());out=root/args.run_id;out.mkdir(exist_ok=True)
    exe=root/'build/bin/llama-mtmd-cli';model=root/'models/SmolVLM2-500M-Video-Instruct-Q8_0.gguf';projector=root/'models/mmproj-SmolVLM2-500M-Video-Instruct-Q8_0.gguf'
    assert all(p.exists() for p in (exe,model,projector))
    rows=[];started=time.monotonic()
    for mode in ('raw','hybrid'):
        for case in inputs['cases']:
            number=len(rows)+1
            assert number<=inputs['max_generations'] and time.monotonic()-started<600
            identity=case['id']+'-'+mode
            claim=out/(identity+'-attempt.json')
            with claim.open('x') as f:json.dump(dict(generation_number=number,id=identity,training=False),f)
            images=[root/'input'/f'healthfx-{t:.1f}.png' for t in case['times']];assert all(p.exists() for p in images)
            prompt=prompt_for(inputs,case,mode)
            command=[str(exe),'-m',str(model),'--mmproj',str(projector),
                     '--no-mmproj-offload','-ngl','0','--no-warmup','-t','2','-tb','2','-c','2048','-n','96',
                     '--temp','0','--seed','42','--image',','.join(map(str,images)),'-p',prompt]
            result=bounded_command(command,120)
            (out/(identity+'-stdout.txt')).write_text(result.pop('stdout'))
            stderr=result.pop('stderr');(out/(identity+'-stderr.txt')).write_text(stderr)
            answer=parse_answer((out/(identity+'-stdout.txt')).read_text())
            row=dict(id=identity,mode=mode,case_id=case['id'],prompt=prompt,answer=answer,
                     **result)
            rows.append(row);(out/'RESPONSES.json').write_text(json.dumps(rows,indent=2)+'\n')
            print(json.dumps(row),flush=True)
            if result['timed_out'] or result['returncode']!=0:break
        if rows[-1]['timed_out'] or rows[-1]['returncode']!=0:break
    (out/'SUMMARY.json').write_text(json.dumps(dict(runtime='Pi CPU llama.cpp',model='SmolVLM2-500M-Video-Instruct Q8',
        generations=len(rows),max_generations=inputs['max_generations'],training=0,new_pose_calls=0,
        measured_wall_includes='fresh process model loading, image encoding, prompt prefill and generation',
        context='sampled frames, no direct audio; generic prompted model, not specialized coaching release',
        total_seconds=time.monotonic()-started),indent=2)+'\n')
if __name__=='__main__':main()
