"""Execute the approved repaired posture fit test, only after strict preflight."""
import argparse
import gc
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time
import traceback

from mirrorcoach.field_objective import decision_masks
from mirrorcoach.packet_contract import score_response, validate_selection
from mirrorcoach.repaired_run import diagnostic_pass, fit_pass, grid_check, isolated_helpers, relative_ticks, retention_pass, sha, verify_freeze
from scripts.audit_instruction_pipeline import checked_member
from scripts.training.run_field_balanced_pilot import HELPER_SHA, decision_loss_parts, memory_free


def verify_pixels(pixels, frames, processor, grid, np):
    """Invert installed Qwen3-VL patch layout and compare each normalized frame."""
    t,h,w = grid[0]; p = processor.patch_size; m = processor.merge_size; temporal = processor.temporal_patch_size
    restored = np.asarray(pixels).reshape(t,h//m,w//m,m,m,3,temporal,p,p)
    restored = restored.transpose(0,6,5,1,3,7,2,4,8).reshape(t*temporal,3,h*p,w*p).transpose(0,2,3,1)
    expected = frames.astype(np.float32)
    if processor.do_rescale: expected = expected * processor.rescale_factor
    if processor.do_normalize:
        expected = (expected-np.array(processor.image_mean,dtype=np.float32))/np.array(processor.image_std,dtype=np.float32)
    np.testing.assert_allclose(restored,expected,rtol=1e-5,atol=2e-6)
    return float(np.max(np.abs(restored-expected)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--freeze',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--train-if-preflight-passes',action='store_true')
    a = p.parse_args(); repo = Path(__file__).resolve().parents[2]
    packet, settings, order = verify_freeze(a.freeze,repo)
    if a.output.exists(): raise FileExistsError('Do not overwrite a previous run')
    base = a.workspace/'training_smoke_2026-11-02/base/qwen3-vl-2b-4bit'
    parent = a.workspace/'activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152'
    hashes = {'adapters.safetensors':settings['parent']['adapter_sha256'],
              'optimizer_state.safetensors':settings['parent']['optimizer_sha256']}
    if any(sha(parent/n)!=h for n,h in hashes.items()) or sha(base/'model.safetensors')!=settings['base']['model_sha256']:
        raise ValueError('Base or parent identity changed')
    authority = json.loads((repo/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text())
    audit_root = repo/'benchmarks/training-runs/2026-11-03/pipeline-audit-v1'
    audit = json.loads((audit_root/'reviewed-records.json').read_text())['records']; audits={r['unit_id']:r for r in audit}
    exposed = {r['canonical_family'] for r in audit if r['historical_local_role']=='development_validation'}
    selection = json.loads((audit_root/'selection.json').read_text())['packets']; origins={r['id']:r for r in selection}
    for origin in origins.values():
        if sha(origin['path'])!=origin['sha256']: raise ValueError('Original delivery changed')
        if 'frame_bundle' in origin and sha(origin['frame_bundle'])!=origin['frame_bundle_sha256']:
            raise ValueError('Frame bundle changed')
    for row in packet['records']: validate_selection(row,audits[row['unit_id']],authority,exposed)
    for row in packet['replay']+packet['protected_monitoring']:
        if sha(row['input_cache_path'])!=row['input_cache_sha256']: raise ValueError('Legacy input changed')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    import numpy as np
    from PIL import Image, ImageOps
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load, prepare_inputs
    from mlx_vlm.trainer import prepare_model_for_training
    from mlx_vlm.trainer.common.utils import save_trainable_weights
    from mlx_vlm.trainer.vlm.sft.runtime import forward_vlm_logits
    from mlx_vlm import generate
    a.output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic(); status=dict(status='running',updates=0,generations=0,events=[])

    def write(name,value):
        (a.output/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

    def log(event,**data):
        status.update(data); status['events'].append(dict(event=event,elapsed=time.monotonic()-started,**data)); write('status.json',status)
        print(json.dumps(dict(event=event,**data)),flush=True)

    def memory(): return memory_free(subprocess.check_output(['memory_pressure','-Q'],text=True))
    def guard():
        free=memory()
        if free<20: raise RuntimeError('Stop: memory free below approved20percent')
        return free

    scope=dict(globals()); scope.update(locals()); scope.update(BASE=base,PARENT=a.workspace)
    names={'sha','flat','compare','frozen','get_model','get_optimizer','step','batch','gen','parse','swap'}
    isolated_helpers(repo/'scripts/training/run_paired_torso_pilot.py',HELPER_SHA,names,scope)
    scope.update(memory=memory,guard=guard)
    mx.set_memory_limit(6*1024**3); mx.set_cache_limit(256*1024**2)
    fit=[r for r in packet['records'] if r['local_role']=='fit']
    diagnostics=[r for r in packet['records'] if r['local_role']=='exposed_diagnostic']
    train_rows=fit+packet['replay']; by_id={r['id']:r for r in train_rows}
    rubric={r['id']:r for r in json.loads((a.freeze/'frozen/posture-rubric.json').read_text())['cases']}
    prepared={}; generation_batches={}; receipts=[]; steps=[]; latest_fit=[]; fit_at=None

    def new_batch(processor,row,target=None):
        origin=origins[audits[row['unit_id']]['packet_id']]; arrays=[]; frame_receipts=[]
        for frame in row['frames']:
            if frame['bundle_member']:
                with tarfile.open(origin['frame_bundle']) as archive:
                    data=checked_member(archive,frame['bundle_member'],frame['sha256'])
            else:
                root=Path(origin['frame_root']).resolve(); path=(root/frame['original_packet_path']).resolve()
                if not path.is_relative_to(root): raise ValueError('Unsafe direct frame path')
                data=path.read_bytes()
                if hashlib.sha256(data).hexdigest()!=frame['sha256']: raise ValueError('Frame changed')
            with Image.open(io.BytesIO(data)) as source: image=source.convert('RGB')
            if image.size!=(frame['width'],frame['height']) or hashlib.sha256(image.tobytes()).hexdigest()!=frame['pixel_sha256']:
                raise ValueError('Decoded image differs from visual audit')
            contained=ImageOps.contain(image,(384,192),Image.Resampling.BICUBIC)
            canvas=Image.new('RGB',(384,192)); canvas.paste(contained,((384-contained.width)//2,(192-contained.height)//2))
            array=np.asarray(canvas); arrays.append(array)
            frame_receipts.append(dict(source_sha256=frame['sha256'],canvas_rgb_sha256=hashlib.sha256(array.tobytes()).hexdigest(),source_pts_seconds=frame['source_pts_seconds']))
        frames=np.stack(arrays); nframes=len(frames); ticks=relative_ticks([f['source_pts_seconds'] for f in row['frames']])
        processor.video_processor.min_pixels=nframes*128*128; processor.video_processor.max_pixels=nframes*384*192
        messages=[dict(role='user',content=[dict(type='video'),dict(type='text',text=row['input_prompt'])])]
        args=dict(videos=[frames],fps=1e6,min_frames=nframes,max_frames=nframes,nframes=nframes,padding=False,
                  video_metadata=[dict(total_num_frames=ticks[-1]+1,fps=1e6,frames_indices=ticks,width=384,height=192,duration=(ticks[-1]+1)/1e6)])
        prefix=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        batch=prepare_inputs(processor,prompts=prefix,**args); n=batch['input_ids'].shape[-1]
        grid=batch['video_grid_thw'].tolist(); tokens=grid_check(grid,nframes)
        error=verify_pixels(batch['pixel_values_videos'],frames,processor.video_processor,grid,np)
        decoded=processor.tokenizer.decode(batch['input_ids'].tolist()[0],skip_special_tokens=False)
        centers=[float(v) for v in re.findall(r'<([0-9.]+) seconds>',decoded)]
        expected_centers=[sum(ticks[i:i+2])/2e6 for i in range(0,nframes,2)]
        if len(centers)!=len(expected_centers) or any(abs(x-y)>.051 for x,y in zip(centers,expected_centers)):
            raise ValueError('Temporal groups differ from declared source-clock centers')
        meta=dict(id=row['id'],kind='repaired',grid=grid,merged_visual_tokens=tokens,frame_receipts=frame_receipts,
                  source_ticks=ticks,timebase='microseconds relative to first selected source PTS; not native FPS',
                  temporal_centers_seconds=centers,expected_centers_seconds=expected_centers,pixel_inverse_max_error=error,
                  prompt_sha256=hashlib.sha256(row['input_prompt'].encode()).hexdigest(),
                  decoded_prefix=re.sub(r'<\|video_pad\|>','',decoded))
        generation=dict(batch)
        if target is not None:
            full=processor.apply_chat_template(messages+[dict(role='assistant',content=json.dumps(target,separators=(',',':')))],tokenize=False,add_generation_prompt=False)
            batch=prepare_inputs(processor,prompts=full,**args)
            if batch['input_ids'].tolist()[0][:n]!=generation['input_ids'].tolist()[0]: raise ValueError('Prompt/target token prefix changed')
            batch['completion_mask']=mx.array([[0]*n+[1]*(batch['input_ids'].shape[-1]-n)],dtype=mx.int32)
        return batch,generation,meta

    def prepare(processor,row,is_new,target=True):
        guard()
        if is_new:
            batch,generation,meta=new_batch(processor,row,row['target'] if target else None)
        else:
            generation=scope['batch'](processor,Path(row['input_cache_path']),row['input_prompt'])
            batch=scope['batch'](processor,Path(row['input_cache_path']),row['input_prompt'],row['target']) if target else generation
            grid=generation['video_grid_thw'].tolist()
            meta=dict(id=row['id'],kind='legacy_unchanged',input_cache_sha256=row['input_cache_sha256'],grid=grid,
                      merged_visual_tokens=sum(t*h*w//4 for t,h,w in grid),
                      decoded_prefix=re.sub(r'<\|video_pad\|>','',processor.tokenizer.decode(generation['input_ids'].tolist()[0],skip_special_tokens=False)))
        if target:
            ids=batch['input_ids'].tolist()[0]; n=generation['input_ids'].shape[-1]; completion=ids[n:]
            text=json.dumps(row['target'],separators=(',',':'))
            if processor.tokenizer.decode(completion,skip_special_tokens=True).strip()!=text: raise ValueError('Wrong decoded supervision')
            prefixes=[processor.tokenizer.decode(completion[:i],skip_special_tokens=False) for i in range(len(completion)+1)]
            masks=decision_masks(text,prefixes,n)
            for key,mask in masks.items():
                if any(mask[:n]) or any(w and not c for w,c in zip(mask,batch['completion_mask'].tolist()[0])): raise ValueError('Prompt supervision leakage')
                batch['decision_'+key]=mx.array([mask],dtype=mx.float32)
            meta.update(target=row['target'],completion_ids=completion,decision_masks=masks,
                        value_token_counts={k:sum(v) for k,v in masks.items()},supervised_tokens=len(completion))
        mx.eval(batch,generation); receipts.append(meta); generation_batches[row['id']]=generation
        write('processor-mask-receipts.json',receipts)
        return batch

    def evaluate(model,processor,rows,label,legacy=False):
        model.eval(); result=[]
        for row in rows:
            guard()
            if status['generations']>=75: raise RuntimeError('Approved generation ceiling reached')
            text,seconds=scope['gen'](model,processor,generation_batches[row['id']]); status['generations']+=1
            if legacy:
                value=scope['parse'](text)
                scores=dict(activity_correct=bool(value and value['activity']==row['expected_activity']),
                            standing_nocue=bool(value and value['activity']=='standing' and value['cue'] is None) if row['id'] in packet['preserve_standing_silence'] else None)
            else: scores=score_response(text,rubric[row['id']])
            result.append(dict(id=row['id'],text=text,seconds=seconds,**scores)); write(label+'.json',result)
        log('evaluation',panel=label,generations=status['generations'],complete=sum(r.get('complete',False) for r in result),rows=len(result))
        return result

    try:
        from importlib.metadata import version
        write('approval-and-code.json',dict(user_approved_settings=True,train_if_preflight_passes=a.train_if_preflight_passes,
              settings_sha256=sha(a.freeze/'PROPOSED_SETTINGS.json'),evaluation_lock_sha256=sha(a.freeze/'EVALUATION_LOCK.json'),
              runner_sha256=sha(Path(__file__)),mechanics_sha256=HELPER_SHA,base_sha256=settings['base']['model_sha256'],parent_hashes=hashes,
              runtime={k:version(k) for k in ('mlx','mlx-vlm','numpy','transformers')},start_swap=scope['swap']()))
        log('assets_verified',updates=0)
        model,processor=scope['get_model'](parent); optimizer=scope['get_optimizer'](model,parent)
        optimizer.learning_rate=2e-5; mx.eval(optimizer.state)
        if int(optimizer.step.item())!=152 or list(optimizer.betas)!=[.9,.999] or optimizer.eps!=1e-8 or optimizer.bias_correction:
            raise ValueError('Restored optimizer settings differ')
        initial=scope['flat'](model.trainable_parameters()); frozen_before=scope['frozen'](model)
        if len(initial)!=16: raise ValueError('Trainable tensor count differs')
        adapters=[]
        for name,module in model.named_modules():
            if hasattr(module,'lora_a') and hasattr(module,'lora_b'):
                if module.lora_a.shape[-1]!=8 or module.lora_b.shape[0]!=8 or float(module.scale)!=2 or module.dropout._p_1!=1:
                    raise ValueError('LoRA rank/scale differs from approved settings')
                if not any('layers.'+str(i)+'.' in name for i in (24,25,26,27)) or not name.endswith(('q_proj','v_proj')):
                    raise ValueError('Unexpected trainable LoRA location')
                adapters.append(dict(path=name,rank=8,scale=float(module.scale)))
        if len(adapters)!=8: raise ValueError('LoRA module count differs')
        write('optimizer-preflight.json',dict(step=int(optimizer.step.item()),effective_lr=float(optimizer.learning_rate.item()),
              betas=list(optimizer.betas),epsilon=optimizer.eps,bias_correction=optimizer.bias_correction,trainable_paths=list(initial),adapters=adapters))
        for row in train_rows:
            prepared[row['id']]=prepare(processor,row,row['id'] in {r['id'] for r in fit})
        for row in packet['protected_monitoring']: prepare(processor,row,False,target=False)
        # No diagnostic generations or teacher-forced targets before the fit gate.
        for row in diagnostics: prepare(processor,row,True,target=False)
        log('processor_preflight_passed',prepared_training_rows=len(prepared),receipt_rows=len(receipts),updates=0)
        baseline=evaluate(model,processor,packet['protected_monitoring'],'baseline-retention',legacy=True)
        if not retention_pass(baseline,packet['preserve_exact_six'],packet['preserve_standing_silence']):
            write('summary.json',dict(status='baseline_retention_failed',updates=0,incumbent='step152',training_started=False)); log('stopped',status='stopped',reason='baseline_retention_failed'); return
        latest_fit=evaluate(model,processor,fit,'baseline-fit'); fit_at=0
        log('all_preflight_gates_passed',updates=0)
        if not a.train_if_preflight_passes:
            write('summary.json',dict(status='preflight_only_passed',updates=0)); log('complete',status='complete'); return
        def loss(m,b):
            values=decision_loss_parts(m,b,forward=forward_vlm_logits,mx=mx,nn=nn)
            return .5*(values['activity']+values['cue'])
        gradient_fn=nn.value_and_grad(model,loss); mx.reset_peak_memory(); stop='maximum_94_updates'; preserved=True
        for key in order:
            model.train(); row=scope['step'](model,optimizer,prepared[key],gradient_fn)
            row.update(id=key,relative_update=len(steps)+1); steps.append(row); write('training-steps.json',steps)
            log('optimizer_update',updates=len(steps),global_step=int(optimizer.step.item()),loss=row['loss'])
            if len(steps) in (12,24,47,94):
                retention=evaluate(model,processor,packet['protected_monitoring'],'retention-after-'+str(len(steps)),legacy=True)
                preserved=retention_pass(retention,packet['preserve_exact_six'],packet['preserve_standing_silence'])
                if not preserved: stop='same_case_retention_regression'; break
            if len(steps) in (47,94): latest_fit=evaluate(model,processor,fit,'fit-after-'+str(len(steps))); fit_at=len(steps)
        gate=preserved and len(steps)==94 and fit_pass(latest_fit,fit)
        terminal=evaluate(model,processor,diagnostics,'terminal-exposed-diagnostics') if gate else []
        checkpoint=a.output/'terminal-checkpoint'; checkpoint.mkdir()
        save_trainable_weights(model,checkpoint/'adapters.safetensors')
        mx.save_safetensors(str(checkpoint/'optimizer_state.safetensors'),dict(tree_flatten(optimizer.state)))
        write('terminal-checkpoint/checkpoint.json',dict(branch='repaired-task-v1-from-152',global_step=int(optimizer.step.item()),
              parent_step=152,parent_checkpoint=str(parent),parent_hashes=hashes,adapter_sha256=sha(checkpoint/'adapters.safetensors'),
              optimizer_sha256=sha(checkpoint/'optimizer_state.safetensors')))
        trained=scope['flat'](model.trainable_parameters()); changed=sum(not np.array_equal(initial[k],trained[k]) for k in initial)
        unchanged=scope['frozen'](model)==frozen_before
        if not changed or not unchanged or any(sha(parent/n)!=h for n,h in hashes.items()) or sha(base/'model.safetensors')!=settings['base']['model_sha256']:
            raise ValueError('Frozen/parent invariance or adapter change check failed')
        del prepared, generation_batches,model,processor,optimizer,gradient_fn,initial
        gc.collect(); mx.clear_cache(); model,processor=scope['get_model'](checkpoint)
        if any(not np.array_equal(trained[k],v) for k,v in scope['flat'](model.trainable_parameters()).items()): raise ValueError('Checkpoint reload mismatch')
        summary=dict(status='completed',updates=len(steps),global_step=152+len(steps),stop_reason=stop,same_six_preserved=preserved,
                     latest_fit_evaluated_at_update=fit_at,latest_fit_complete=sum(r['complete'] for r in latest_fit),
                     terminal_fit_evaluated=fit_at==len(steps),fit_gate_passed=gate,development_evaluated=bool(terminal),
                     exposed_gate_passed=diagnostic_pass(terminal,[rubric[r['id']] for r in diagnostics]) if terminal else None,
                     exposed_complete=sum(r['complete'] for r in terminal),generations=status['generations'],
                     optimizer_seconds=sum(r['seconds'] for r in steps),peak_mlx_bytes=max(r['peak_mlx_bytes'] for r in steps),
                     total_seconds=time.monotonic()-started,changed_adapter_tensors=changed,frozen_base_unchanged=unchanged,
                     parent_unchanged=True,reload_exact=True,incumbent='step152',product_accepted=False,end_swap=scope['swap']())
        write('summary.json',summary); log('complete',status='complete',result=summary)
    except Exception as exc:
        write('failure.json',dict(error=str(exc),traceback=traceback.format_exc(),updates=len(steps),generations=status['generations']))
        log('failed',status='failed',error=str(exc),updates=len(steps)); raise


if __name__=='__main__':
    main()
