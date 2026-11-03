"""Staged two-image landmark inspection; fixed side, no tracking or training."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import time

from scripts.audit_world_pose import angle3

CHAINS={'left':(23,25,27),'right':(24,26,28)}


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_spec(path):
    packet=json.loads(Path(path).read_text());images=packet['images']
    if set(images)!={'A','B'}: raise ValueError('Exactly two fixed images A and B required')
    if images['A']['sha256']==images['B']['sha256']: raise ValueError('Distinct image pair required')
    for info in images.values():
        if not math.isfinite(info['source_pts_seconds']) or info['source_pts_seconds']<0:
            raise ValueError('Finite nonnegative source time required')
        if sha(info['path'])!=info['sha256']: raise ValueError('Fixed image changed')
    return images,packet.get('clip_name','Healthfx side-view squat')


def projected_angle(points,width,height,side):
    if side not in CHAINS: raise ValueError('Explicit fixed model side required')
    selected=[points[i] for i in CHAINS[side]]
    if any(len(p)!=4 or not all(math.isfinite(x) for x in p) for p in selected):
        raise ValueError('Finite image landmarks required')
    if any(p[3]<.6 or not 0<=p[0]<=1 or not 0<=p[1]<=1 for p in selected): return None
    return angle3(*[(p[0]*width,p[1]*height,0.) for p in selected])


def plot(image,points,sides,path,title):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from PIL import Image
    im=Image.open(image).convert('RGB');w,h=im.size
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    colors={'left':'deepskyblue','right':'darkorange'};xs=[];ys=[]
    for ax in axes:
        ax.imshow(im)
        for side in sides:
            xyz=[points[i] for i in CHAINS[side]];xx=[p[0]*w for p in xyz];yy=[p[1]*h for p in xyz]
            ax.plot(xx,yy,'o-',color=colors[side],linewidth=2,markersize=5,label='model '+side)
            for label,x,y,p in zip(('hip','knee','ankle'),xx,yy,xyz):
                ax.annotate(f'{side[0].upper()} {label} v={p[3]:.2f}',(x,y),xytext=(8,4),textcoords='offset points',fontsize=8,color=colors[side],bbox=dict(facecolor='black',alpha=.65,pad=1))
            xs.extend(xx);ys.extend(yy)
        ax.legend(loc='upper right',fontsize=8);ax.set_aspect('equal')
    axes[0].set_title('Original full-body context; detector input unchanged')
    axes[1].set_xlim(max(0,min(xs)-35),min(w,max(xs)+55));axes[1].set_ylim(min(h,max(ys)+15),max(0,min(ys)-15))
    axes[1].set_title('Enlarged inspection only; not model input')
    fig.suptitle(title+'\nEstimated landmarks; physical side/identity requires visual review',fontsize=11)
    fig.tight_layout();fig.savefig(path,dpi=140);plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',choices=['a','b'],required=True)
    p.add_argument('--side',choices=CHAINS);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--spec',type=Path,help='Frozen two-image packet; defaults to historical Healthfx pair')
    args=p.parse_args();repo=Path(__file__).resolve().parents[1];out=args.output
    if args.stage=='a' and out.exists(): raise FileExistsError('No repeated inference or overwrite')
    if args.stage=='b' and (not args.side or not (out/'A.json').exists() or (out/'selection.json').exists()):
        raise ValueError('StageA inspection and a first locked side are required')
    spec_path=args.spec or repo/'benchmarks/training-runs/2026-11-03/knee-pair-probe-v1/declaration.json'
    spec,clip_name=load_spec(spec_path);spec_hash=sha(spec_path)
    import mediapipe as mp
    from PIL import Image
    import numpy as np
    contract=json.loads((repo/'benchmarks/offline-results/DC-006/world-cache-metadata.json').read_text())['contract']
    assets={}
    for name,expected in contract['model_assets'].items():
        path=Path(mp.__file__).parent/name
        if not path.is_file() or sha(path)!=expected['sha256']: raise ValueError('Existing model missing/changed; no downloads')
        assets[name]=expected['sha256']
    if mp.__version__!=contract['mediapipe']: raise ValueError('Model environment changed')
    config=dict(static_image_mode=True,model_complexity=1,smooth_landmarks=False,enable_segmentation=False,min_detection_confidence=.5)
    if args.stage=='a':
        out.mkdir(parents=True)
        (out/'contract.json').write_text(json.dumps(dict(images=spec,assets=assets,configuration=config,maximum_detections=2,
               clip_name=clip_name,spec_sha256=spec_hash,runner_sha256=sha(Path(__file__)),
               side_selection='Visual review of A only, lock before B; no per-frame side switching',training_updates=0),indent=2)+'\n')
    else:
        saved=json.loads((out/'contract.json').read_text())
        if (saved['images']!=spec or saved['assets']!=assets or saved['configuration']!=config
            or saved['spec_sha256']!=spec_hash or saved['runner_sha256']!=sha(Path(__file__))):
            raise ValueError('Stage contract changed')
        (out/'selection.json').write_text(json.dumps(dict(side=args.side,indices=CHAINS[args.side],selected_from='A visual inspection before B inference',physical_identity='Requires final overlay review; model labels are not independent anatomical truth'),indent=2)+'\n')
    os.environ.setdefault('MPLCONFIGDIR',str(out/'matplotlib-cache'))
    label=args.stage.upper();im=Image.open(spec[label]['path']).convert('RGB');start=time.perf_counter()
    with mp.solutions.pose.Pose(**config) as detector:
        result=detector.process(np.asarray(im))
    if not result.pose_landmarks: raise ValueError('No pose; stop without retry')
    points=[[float(x.x),float(x.y),float(x.z),float(x.visibility)] for x in result.pose_landmarks.landmark]
    (out/(label+'.json')).write_text(json.dumps(dict(label=label,source=spec[label],image_size=im.size,points=points,
                detection_seconds=time.perf_counter()-start),indent=2)+'\n')
    if label=='A':
        plot(spec['A']['path'],points,['left','right'],out/'A-selection-preview.png',f"{clip_name} | A: source{spec['A']['source_pts_seconds']:.3f}s | candidate chains")
        print('A detected once; inspect preview and lock a visible chain before stageB.')
    else:
        rows=[]
        for name in ('A','B'):
            r=json.loads((out/(name+'.json')).read_text());w,h=r['image_size']
            angle=projected_angle(r['points'],w,h,args.side)
            rows.append(dict(image=name,side=args.side,indices=CHAINS[args.side],projected_internal_angle_degrees=angle,
                        minimum_visibility=min(r['points'][i][3] for i in CHAINS[args.side])))
            plot(spec[name]['path'],r['points'],[args.side],out/(name+'-selected.png'),f"{clip_name} | {name}: source{spec[name]['source_pts_seconds']:.3f}s | fixed model-{args.side} chain")
        summary=dict(rows=rows,two_independent_still_detections=True,continuous_tracking_tested=False,training_updates=0,
                     geometry_ready=all(r['projected_internal_angle_degrees'] is not None for r in rows),
                     physical_identity_verified=False,limits='Projected image geometry only; fixed model label is not proof of physical leg identity or anatomical 3D accuracy. No form verdict.')
        (out/'measurements.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
