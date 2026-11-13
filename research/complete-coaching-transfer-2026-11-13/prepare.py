"""Prepare frozen source-native samples and selected-person activity crops."""
import json,hashlib,math,sys,subprocess,time,select
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PRIVATE=ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13'
sys.path.insert(0,str(ROOT/'research/activity-person-lock-2026-11-13'))
from tracker import SeededPersonTrack
sys.path.insert(0,str(ROOT/'research/activity-person-focus-2026-11-13'))
from focus import focused_roi
sys.path.insert(0,str(ROOT/'research/activity-full-panel-2026-11-12'))
from framing import square_roi

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(name,value):
    with (HERE/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def native_index(t,fps):return math.ceil(t*fps-1e-8)-1

def main():
    import cv2,numpy as np
    contract=json.loads((HERE/'CONTRACT.json').read_text());source=Path(contract['source']['path']);assert sha(source)==contract['source']['sha256']
    cap=cv2.VideoCapture(str(source));assert cap.isOpened();fps=cap.get(5);total=int(cap.get(7));start=27.;end=total/fps
    assert 49.3<end<49.4
    pose_times=[start+i/5 for i in range(math.floor((end-start)*5)+1)]+[end]
    activity_times=[float(t) for t in range(27,50)]+[end]
    pose_ids=[native_index(t,fps) for t in pose_times];act_ids=[native_index(t,fps) for t in activity_times]
    needed=set(pose_ids+act_ids);frames={}
    for i in range(total):
        ok,bgr=cap.read();assert ok
        if i in needed:frames[i]=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
    cap.release();assert len(frames)==len(needed)
    for name,indices in [('pose',pose_ids),('activity',act_ids)]:
        np.savez_compressed(PRIVATE/(name+'-frames.npz'),indices=np.array(indices),frames=np.array([frames[i] for i in indices]))
    pose=[dict(end=t,native_index=i) for t,i in zip(pose_times,pose_ids)]
    save('POSE_INPUTS.json',dict(file=str(PRIVATE/'pose-frames.npz'),sha256=sha(PRIVATE/'pose-frames.npz'),fps=fps,size=[640,360],cases=pose))
    detector=ROOT/'benchmarks/private/activity-full-panel-2026-11-12/person-boxes'
    policy=json.loads((ROOT/'research/activity-full-panel-2026-11-12/FRAMING_POLICY.json').read_text());assert sha(detector)==policy['helper_sha256']
    process=subprocess.Popen([str(detector)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    track=SeededPersonTrack();cases=[];detections=[]
    for n,(t,i) in enumerate(zip(activity_times,act_ids)):
        image=frames[i];path=PRIVATE/'current-person.png';assert cv2.imwrite(str(path),cv2.cvtColor(image,cv2.COLOR_RGB2BGR))
        a=time.perf_counter();process.stdin.write(json.dumps({'path':str(path)})+'\n');process.stdin.flush()
        assert select.select([process.stdout],[],[],30)[0];d=json.loads(process.stdout.readline());elapsed=time.perf_counter()-a;assert 'error'not in d
        boxes=d['boxes']
        if n==0:
            assert len(boxes)==1,'Reviewed solo trainee seed required';chosen=0;track.seed(image,boxes[chosen],t)
        else:chosen,_=track.select(image,boxes,t)
        box=boxes[chosen] if chosen is not None else None
        roi=square_roi([box],640,360,.03) if box else [0,0,640,360]
        if box:roi=focused_roi(chosen,boxes,roi,640,360)
        case=dict(case_id=f'W{t:g}',source='washington',end=t,native_indices=[i],roi=roi,box=box,detector_seconds=elapsed)
        cases.append(case);detections.append(dict(case_id=case['case_id'],boxes=boxes,selected_index=chosen))
    process.stdin.close();assert process.wait(timeout=15)==0
    settings=json.loads((ROOT/'research/activity-person-focus-2026-11-13/SETTINGS.json').read_text())
    settings['prompt_by_source']={'washington':settings['prompt_by_source']['tabata']};settings['maximum_activity_calls']=72
    settings['visibility_prompt']=json.loads((ROOT/'research/activity-descent-visibility-2026-11-13/SETTINGS.json').read_text())['prompt_by_source']['tabata']
    save('SETTINGS.json',settings);save('INPUTS.json',dict(caches={'washington':dict(file=str(PRIVATE/'activity-frames.npz'),sha256=sha(PRIVATE/'activity-frames.npz'),fps=fps)},cases=cases,settings_sha256=sha(HERE/'SETTINGS.json')))
    save('DETECTIONS.json',detections);save('INPUTS.sha.json',dict(sha256=sha(HERE/'INPUTS.json')))
    print('Prepared',len(cases),'activity and',len(pose),'pose samples;source',start,end,flush=True)

if __name__=='__main__':main()
