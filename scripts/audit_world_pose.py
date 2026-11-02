"""Evaluate installed pretrained world landmarks; estimates are not form verdicts."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

TITLE = 'Marine Bodyweight Squat - 14 seconds, five accepted repetitions'
TRIPLES = {'left_knee': (23,25,27), 'right_knee': (24,26,28),
           'left_hip': (11,23,25), 'right_hip': (12,24,26)}
CONFIG = {'model_complexity': 1, 'smooth_landmarks': True,
          'min_detection_confidence': .5, 'min_tracking_confidence': .5}


def angle3(a, b, c):
    if any(len(p) != 3 or not all(math.isfinite(x) for x in p) for p in (a,b,c)):
        raise ValueError('Finite 3D points required')
    u = [x-y for x,y in zip(a,b)]; v = [x-y for x,y in zip(c,b)]
    denominator = math.sqrt(sum(x*x for x in u)*sum(x*x for x in v))
    if denominator < 1e-12:
        raise ValueError('Degenerate 3D joint')
    return math.degrees(math.acos(max(-1.,min(1.,sum(x*y for x,y in zip(u,v))/denominator))))


def world_features(world, image):
    if any(len(points) != 33 or any(len(p) != 4 or not all(math.isfinite(x) for x in p) for p in points) for points in (world,image)):
        raise ValueError('33 finite world/image landmarks required')
    result = {}
    for name, indices in TRIPLES.items():
        result[name+'_degrees'] = None
        visible = min(min(world[i][3],image[i][3]) for i in indices)
        result[name+'_visibility'] = visible
        in_frame = all(0 <= image[i][j] <= 1 for i in indices for j in (0,1))
        if visible >= .6 and in_frame:
            try: result[name+'_degrees'] = angle3(*(world[i][:3] for i in indices))
            except ValueError: pass
    result['left_visibility'] = result['left_knee_visibility']
    result['right_visibility'] = result['right_knee_visibility']
    return result


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--title', default=TITLE)
    parser.add_argument('--label', default='Marine Bodyweight Squat')
    parser.add_argument('--horizontal-flip', action='store_true')
    args = parser.parse_args()
    import cv2
    import mediapipe as mp
    import numpy as np
    from audit_squat_motion import propose_phases
    args.output.mkdir(parents=True,exist_ok=True)
    assets = {}
    for name in ('modules/pose_landmark/pose_landmark_full.tflite',
                 'modules/pose_detection/pose_detection.tflite'):
        p = Path(mp.__file__).parent/name
        if not p.is_file(): raise ValueError('Required installed model missing: '+name)
        assets[name] = {'sha256':digest(p),'bytes':p.stat().st_size}
    contract = {'video_sha256':digest(args.video), 'mediapipe':mp.__version__,
                'configuration':CONFIG,'model_assets':assets}
    if args.horizontal_flip:contract['input_transform']='horizontal_flip_before_inference'
    cache = args.output/'world-cache.npz';meta = args.output/'world-cache-metadata.json'
    reused = False; process_seconds = 0.; began = time.perf_counter()
    if cache.exists() and meta.exists():
        metadata = json.loads(meta.read_text())
        if metadata['contract'] != contract or metadata['cache_sha256'] != digest(cache):
            raise ValueError('World cache contract/hash mismatch')
        with np.load(cache,allow_pickle=False) as data:
            times, worlds, images = data['seconds'],data['world'],data['image']
        reused = True
    else:
        cap = cv2.VideoCapture(str(args.video));fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or abs(fps-16.) > 1e-6:
            raise ValueError('This runner requires the prepared 16fps Marine clip')
        times=[];worlds=[];images=[]
        with mp.solutions.pose.Pose(**CONFIG) as model:
            while True:
                ok,frame=cap.read()
                if not ok:break
                if args.horizontal_flip:frame=frame[:,::-1].copy()
                started=time.perf_counter();result=model.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));process_seconds+=time.perf_counter()-started
                def points(landmarks):
                    return np.array([[p.x,p.y,p.z,p.visibility] for p in landmarks.landmark],dtype=np.float32) if landmarks else np.zeros((33,4),dtype=np.float32)
                times.append(len(times)/fps);worlds.append(points(result.pose_world_landmarks));images.append(points(result.pose_landmarks))
        cap.release()
        if not times:raise ValueError('No decoded frames')
        times=np.asarray(times);worlds=np.stack(worlds);images=np.stack(images)
        np.savez_compressed(cache,seconds=times,world=worlds,image=images)
        metadata={'contract':contract,'cache_sha256':digest(cache),'first_extraction_process_seconds':process_seconds,
                  'timing':'Prepared CFR 16fps playback; source offsets retained in clip manifest. Physical speed not independently verified.'}
        meta.write_text(json.dumps(metadata,indent=2)+'\n')
    elapsed=time.perf_counter()-began
    if worlds.shape != (len(times),33,4) or images.shape != worlds.shape or not np.isfinite(worlds).all() or not np.isfinite(images).all() or not len(times) or not np.isfinite(times).all() or np.any(np.diff(times)<=0):
        raise ValueError('Invalid world cache dimensions/values/time')
    rows=[{'seconds':float(t),**world_features(w.tolist(),p.tolist())} for t,w,p in zip(times,worlds,images)]
    proposals=propose_phases(rows,'right')
    proposals['limits']='Native estimated 3D-angle velocity phases in playback time; model smoothing and EMA can bias boundaries. Not reviewed timing, anatomical thresholds or a universal tempo target.'
    report={'title':args.title,'contract':contract,'frames':len(rows),'cache_reused':reused,
            'extraction_or_load_wall_seconds':elapsed,'process_seconds_this_run':process_seconds,
            'first_extraction_process_seconds':metadata['first_extraction_process_seconds'],
            'features':{},'phase_proposals':proposals,
            'limits':'Monocular pretrained 3D estimates, not calibrated joint anatomy or validated coaching. Phase proposals reuse prior settings and are not reviewed tempo labels. Preserve clip-specific censored endpoints from review metadata. No count or correctness score.'}
    for name in TRIPLES:
        values=[row[name+'_degrees'] for row in rows if row[name+'_degrees'] is not None]
        report['features'][name]={'usable_frames':len(values),'minimum_degrees':min(values) if values else None,'maximum_degrees':max(values) if values else None}
    (args.output/'world-features.json').write_text(json.dumps(rows,allow_nan=False)+'\n')
    (args.output/'world-report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    cap=cv2.VideoCapture(str(args.video));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    temporary=args.output/'overlay-intermediate.mp4'
    writer=cv2.VideoWriter(str(temporary),cv2.VideoWriter_fourcc(*'mp4v'),16,(w,h))
    if not writer.isOpened():raise ValueError('Overlay encoder unavailable')
    for index,row in enumerate(rows):
        ok,frame=cap.read()
        if not ok:raise ValueError('Overlay decode truncated')
        if args.horizontal_flip:frame=frame[:,::-1].copy()
        for a,b in ((11,23),(12,24),(23,25),(25,27),(24,26),(26,28)):
            p,q=images[index,a],images[index,b]
            if min(p[3],q[3])>=.6:cv2.line(frame,(round(p[0]*w),round(p[1]*h)),(round(q[0]*w),round(q[1]*h)),(0,255,255),2)
        lines=[args.label+' | 3D estimates',f"{row['seconds']:.3f}s | not a form verdict"]
        for side in ('left','right'):
            value=row[side+'_knee_degrees'];lines.append(side+' knee: '+(f'{value:.1f} deg' if value is not None else 'unknown'))
        for i,line in enumerate(lines):
            cv2.putText(frame,line,(8,17+i*17),cv2.FONT_HERSHEY_SIMPLEX,.42,(0,0,0),3)
            cv2.putText(frame,line,(8,17+i*17),cv2.FONT_HERSHEY_SIMPLEX,.42,(255,255,255),1)
        writer.write(frame)
    cap.release();writer.release()
    overlay=args.output/(args.video.stem+'-3d-estimates.mp4')
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-y','-i',str(temporary),'-an','-c:v','libx264','-crf','20','-movflags','+faststart',str(overlay)],check=True)
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(overlay),'-f','null','-'],check=True,capture_output=True)
    temporary.unlink()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,sharex=True,figsize=(10,5))
    for name in TRIPLES:
        axes[0 if 'knee' in name else 1].plot(times,[r[name+'_degrees'] for r in rows],label=name)
    for axis in axes:axis.set_ylabel('Estimated 3D angle');axis.legend()
    axes[1].set_xlabel('Clip playback seconds');fig.suptitle(args.label+' - estimates, not form verdicts');fig.tight_layout()
    fig.savefig(args.output/'world-signals.png',dpi=140);plt.close(fig)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
