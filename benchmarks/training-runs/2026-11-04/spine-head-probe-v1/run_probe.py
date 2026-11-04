"""Two-image head-only pretrained spine-rotation smoke test; no body model."""
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import resource
import subprocess
import time


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024**2),b''):h.update(chunk)
    return h.hexdigest()


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    c=json.loads((root/'CONTRACT.json').read_text())
    def write(name,value):
        with (root/name).open('x') as stream:
            json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    def guard():
        elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
        if elapsed>c['maximum_seconds']:raise RuntimeError('Original30minute inference budget reached')
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if rss>c['maximum_rss_bytes']:raise RuntimeError('8GiB process high-water memory guard')
        pressure=subprocess.check_output(['memory_pressure','-Q'],text=True)
        match=re.search(r'free percentage:\s*(\d+)%',pressure)
        if not match or int(match[1])<c['minimum_free_percent']:raise RuntimeError('20percent free-memory guard')
        return dict(elapsed_seconds=elapsed,peak_rss_bytes=rss,system_free_percent=int(match[1]))
    for name in ['PROTECTED.json','CODE_LOCK.json']:
        for path,h in json.loads((root/name).read_text()).items():
            if sha(repo/path)!=h:raise ValueError('Frozen input/code changed: '+path)
    if sha(c['checkpoint']['path'])!=c['checkpoint']['sha256']:raise ValueError('Checkpoint hash differs')
    write('RUN_LOCK.json',dict(maximum_image_forwards=2,training_updates=0))
    calls=0;started=time.monotonic()
    try:
        baseline=guard()
        spec=importlib.util.spec_from_file_location('mirrorpt_hmr2_head_only',root/'head_only.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        torch=module.torch;torch.set_num_threads(c['cpu_threads']);torch.set_num_interop_threads(1)
        model,cfg,scope,metadata=module.load_head_only(c['checkpoint']['path'],c['config_path'],c['source_lock'],c['mean_params_path'])
        def fingerprint():
            digest=hashlib.sha256()
            for name,tensor in model.state_dict().items():
                digest.update(name.encode());digest.update(str((tuple(tensor.shape),str(tensor.dtype))).encode())
                a=module.np.ascontiguousarray(tensor.detach().cpu().numpy())
                digest.update(memoryview(a).cast('B'))
            return digest.hexdigest()
        before=fingerprint();ready=guard()
        write('PREFLIGHT.json',dict(passed=True,image_forwards=0,baseline_resources=baseline,loaded_resources=ready,**metadata))
        rows=[]
        for case in c['cases']:
            if calls>=c['maximum_image_forwards']:raise RuntimeError('Two-image budget reached')
            bgr=module.cv2.imread(case['path'])
            if bgr is None or list(bgr.shape[1::-1])!=case['image_size']:raise ValueError('Native image differs')
            tensor,input_receipt=module.preprocess_array(bgr,case['person_box_xyxy'],cfg,scope)
            # Save the exact RGB model crop as a private review artifact,not inferred points.
            mean=module.np.asarray(cfg.MODEL.IMAGE_MEAN)[:,None,None]
            std=module.np.asarray(cfg.MODEL.IMAGE_STD)[:,None,None]
            rgb=module.np.clip((tensor[0].numpy()*std+mean)*255,0,255).astype('uint8').transpose(1,2,0)
            private=Path(c['checkpoint']['path']).parent
            module.cv2.imwrite(str(private/(case['id']+'-model-input.png')),rgb[:,:,::-1])
            resources=guard();write(f'image-attempt-{calls+1}.json',dict(id=case['id'],input=input_receipt,resources=resources))
            calls+=1;write(f'call-{calls}.json',dict(image_forwards=calls,maximum=2))
            tick=time.monotonic()
            with torch.inference_mode():output=model(tensor)
            result=module.extract_rotations(output);row=dict(id=case['id'],source_seconds=case['source_seconds'],input=input_receipt,
                result=result,seconds=time.monotonic()-tick,resources_after=guard(),passed_rotation_smoke=True)
            write(case['id']+'-ACTUAL.json',row);rows.append(row)
            print(json.dumps(dict(id=case['id'],local_angles_degrees={k:v['local_angle_from_identity_degrees'] for k,v in result['local_spine_rotations'].items()},seconds=row['seconds'])),flush=True)
        unchanged=fingerprint()==before and sha(c['checkpoint']['path'])==c['checkpoint']['sha256']
        if not unchanged:raise RuntimeError('Model fingerprint changed')
        write('SUMMARY.json',dict(passed_head_only_smoke=True,image_forwards=calls,required=2,weights_unchanged=unchanged,
            training_updates=0,trainable_parameters=0,smpl_body_model_loaded=False,joint_positions_generated=False,
            curvature_accuracy='UNMEASURED',coaching_quality='UNMEASURED',elapsed_model_run_seconds=time.monotonic()-started,
            final_resources=guard()))
    except Exception as error:
        write('STOP.json',dict(error=str(error),image_forwards=calls,training_updates=0));raise


if __name__=='__main__':main()
