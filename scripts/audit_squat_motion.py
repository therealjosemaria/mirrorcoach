"""Cache frozen poses and audit squat motion; no training or form verdict.

Diagnostic counter configuration is fixed here before video evaluation. Report
only counts and events, never the vendor's default quality scores.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

CONFIG = {'upper_threshold': 175., 'lower_threshold': 90.,
          'min_rep_duration': .6, 'max_rep_duration': 30.}
MIN_VISIBILITY = .6


def angle(a, b, c):
    u = (a[0]-b[0], a[1]-b[1]); v = (c[0]-b[0], c[1]-b[1])
    denominator = math.hypot(*u)*math.hypot(*v)
    if denominator < 1e-8:
        raise ValueError('Degenerate angle')
    return math.degrees(math.acos(max(-1., min(1., sum(x*y for x,y in zip(u,v))/denominator))))


def features(points, width, height):
    if len(points) != 33 or min(width,height) <= 0:
        raise ValueError('33 landmarks and valid dimensions required')
    if any(len(p)!=4 or not all(math.isfinite(x) for x in p) for p in points):
        raise ValueError('Finite xy/z/visibility required')
    xy = [(p[0]*width,p[1]*height) for p in points]
    result = {}
    for side, indices in [('left',(23,25,27)),('right',(24,26,28))]:
        visibility = min(points[i][3] for i in indices)
        in_frame = all(0<=points[i][j]<=1 for i in indices for j in (0,1))
        result[side+'_visibility'] = visibility
        result[side+'_knee_degrees'] = None
        if visibility>=MIN_VISIBILITY and in_frame:
            try:
                result[side+'_knee_degrees'] = angle(*(xy[i] for i in indices))
            except ValueError:
                pass
    result['torso_degrees_from_image_vertical'] = None
    if min(points[i][3] for i in (11,12,23,24))>=MIN_VISIBILITY:
        hip = tuple((xy[23][j]+xy[24][j])/2 for j in (0,1))
        shoulder = tuple((xy[11][j]+xy[12][j])/2 for j in (0,1))
        if math.dist(hip,shoulder)>1e-8:
            result['torso_degrees_from_image_vertical'] = math.degrees(math.atan2(shoulder[0]-hip[0],hip[1]-shoulder[1]))
    return result


def count_diagnostic(rows):
    from mirrorcoach.vendor.rep_counter import HysteresisRepCounter
    last = None
    side = None
    counter = HysteresisRepCounter(**CONFIG)
    events = []
    gaps = 0
    for row in rows:
        timestamp = row['seconds']
        if not math.isfinite(timestamp) or last is not None and timestamp<=last:
            raise ValueError('Timestamps must be finite and strictly increasing')
        if last is not None and timestamp-last>.25:
            counter = HysteresisRepCounter(**CONFIG);gaps+=1
        last = timestamp
        if side is None:
            eligible = [s for s in ('left','right') if row.get(s+'_knee_degrees') is not None]
            if eligible:
                side = max(eligible,key=lambda s:row[s+'_visibility'])
        value = row.get(str(side)+'_knee_degrees')
        if value is None:
            counter = HysteresisRepCounter(**CONFIG)
            continue
        _, completed = counter.update(value, visibility=row[side+'_visibility'], timestamp=timestamp)
        if completed:
            events.append(timestamp)
    return {'side_selected_on_first_valid_frame':side,'complete_count':len(events),
            'event_seconds':events,'capture_gap_resets':gaps,'configuration':CONFIG,
            'limits':'Experimental single-angle count diagnostic; not learned form/tempo assessment.'}


def propose_phases(rows, side, alpha=.25, velocity_threshold=5., confirm_frames=3):
    """Draft intervals from past/current projected-angle velocity, not form rules.

    Boundaries are backdated to the first of the confirming samples for review;
    confirmed_at records the actual later detection time. Never claim zero delay.
    """
    ema=last_time=None
    candidate=current=None
    candidate_start=None
    consecutive=0
    segments=[]
    for row in rows:
        t=row['seconds'];value=row.get(str(side)+'_knee_degrees')
        if not math.isfinite(t) or last_time is not None and t<=last_time:raise ValueError('Finite increasing time required')
        gap=last_time is not None and t-last_time>.25
        if value is None or gap:
            if current is not None:segments[-1]['end']=last_time
            ema=None;candidate=current=None;consecutive=0
            last_time=t
            continue
        filtered=value if ema is None else alpha*value+(1-alpha)*ema
        velocity=0 if ema is None else (filtered-ema)/(t-last_time)
        state='descent' if velocity < -velocity_threshold else 'ascent' if velocity > velocity_threshold else 'standing' if filtered>=150 else 'bottom_hold'
        if state!=candidate:candidate=state;candidate_start=t;consecutive=1
        else:consecutive+=1
        if consecutive>=confirm_frames and candidate!=current:
            if current is not None:segments[-1]['end']=candidate_start
            segments.append({'phase':candidate,'start':candidate_start,'end':None,'confirmed_at':t})
            current=candidate
        ema=filtered;last_time=t
    if current is not None:
        step=rows[-1]['seconds']-rows[-2]['seconds'] if len(rows)>1 else 0
        segments[-1]['end']=last_time+step
    return {'status':'algorithm_proposals_not_reviewed_boundaries','side':side,
            'configuration':{'ema_alpha':alpha,'velocity_degrees_per_second':velocity_threshold,
                             'confirm_frames':confirm_frames,'standing_angle_for_phase_only':150},
            'segments':segments,
            'limits':'Angle-velocity phase estimates in source playback time. Projected angles and filtering can bias boundaries; not anatomical thresholds or a universal tempo target.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    import cv2
    import mediapipe as mp
    import numpy as np
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    digest=hashlib.sha256(args.video.read_bytes()).hexdigest()
    args.output.mkdir(parents=True,exist_ok=True)
    cache=args.output/'pose-cache.npz';meta_path=args.output/'pose-cache-metadata.json'
    extractor={'mediapipe':mp.__version__,'model_complexity':1,'min_detection_confidence':.5,'min_tracking_confidence':.5}
    reused=False
    began=time.perf_counter()
    if cache.exists() and meta_path.exists():
        metadata=json.loads(meta_path.read_text())
        if metadata['video_sha256']!=digest or metadata['extractor']!=extractor:
            raise ValueError('Cache contract changed; choose a new output directory')
        if hashlib.sha256(cache.read_bytes()).hexdigest()!=metadata['cache_sha256']:
            raise ValueError('Cache hash changed')
        with np.load(cache,allow_pickle=False) as data:
            times,joints=data['seconds'],data['landmarks']
        width,height=metadata['width'],metadata['height'];reused=True
    else:
        cap=cv2.VideoCapture(str(args.video))
        fps=cap.get(cv2.CAP_PROP_FPS);width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not cap.isOpened() or not np.isfinite(fps) or fps<=0:
            raise ValueError('Invalid video')
        times=[];joints=[];index=0
        with mp.solutions.pose.Pose(**{k:v for k,v in extractor.items() if k!='mediapipe'}) as detector:
            while True:
                ok,image=cap.read()
                if not ok:break
                result=detector.process(cv2.cvtColor(image,cv2.COLOR_BGR2RGB))
                points=np.zeros((33,4),dtype=np.float32)
                if result.pose_landmarks:
                    points=np.array([[p.x,p.y,p.z,p.visibility] for p in result.pose_landmarks.landmark],dtype=np.float32)
                times.append(index/fps);joints.append(points);index+=1
        cap.release()
        if not times:raise ValueError('No frames')
        times=np.array(times);joints=np.stack(joints)
        np.savez_compressed(cache,seconds=times,landmarks=joints)
        metadata={'video_sha256':digest,'extractor':extractor,'width':width,'height':height,
                  'cache_sha256':hashlib.sha256(cache.read_bytes()).hexdigest(),
                  'timing':'Prepared constant-frame-rate clip playback timestamps; source offset recorded separately.'}
        meta_path.write_text(json.dumps(metadata,indent=2)+'\n')
    if joints.shape!=(len(times),33,4) or not np.isfinite(joints).all():
        raise ValueError('Invalid cache shapes/values')
    rows=[{'seconds':float(t),**features(p.tolist(),width,height)} for t,p in zip(times,joints)]
    report={'video_sha256':digest,'frames':len(rows),'cache_reused':reused,
            'extraction_or_cache_load_seconds':time.perf_counter()-began,
            'visibility_threshold':MIN_VISIBILITY,'counter':count_diagnostic(rows),
            'limits':'Pose-derived projected angles, not calibrated anatomy, form verdicts or approved phase timing.'}
    proposals=propose_phases(rows,report['counter']['side_selected_on_first_valid_frame'])
    (args.output/'phase-proposals.json').write_text(json.dumps(proposals,indent=2,allow_nan=False)+'\n')
    for side in ('left','right'):
        values=[r[side+'_knee_degrees'] for r in rows if r[side+'_knee_degrees'] is not None]
        report[side]={'usable_frames':len(values),'minimum_knee_degrees':min(values) if values else None,'maximum_knee_degrees':max(values) if values else None}
    (args.output/'motion-features.json').write_text(json.dumps(rows,allow_nan=False)+'\n')
    (args.output/'motion-report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(10,5),sharex=True)
    for side in ('left','right'):
        axes[0].plot([r['seconds'] for r in rows],[r[side+'_knee_degrees'] for r in rows],label=side)
        axes[1].plot([r['seconds'] for r in rows],[r[side+'_visibility'] for r in rows],label=side)
    axes[0].set_ylabel('Projected knee angle (degrees)');axes[0].legend()
    axes[1].set_ylabel('Minimum joint visibility');axes[1].set_xlabel('Clip playback time (seconds)');axes[1].axhline(MIN_VISIBILITY,ls='--',color='gray')
    fig.tight_layout();fig.savefig(args.output/'motion-signals.png',dpi=140);plt.close(fig)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
