"""Chronological fixed setup replay; no future-state labels enter cue decisions."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import time

from mirrorcoach.stance_reference import REQUIRED, measure, compare
from mirrorcoach.stance_cue_gate import StanceCueGate


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def audit_frame(row, intervals):
    t=row['source_pts_seconds'];rel=row['prediction']['relationship'];cue=row['emitted_cue']
    for name,expected in [('clearly_narrow','narrower'),('settled','matches')]:
        a,b=intervals[name]
        if a<=t<=b and rel!=expected:return 'Wrong raw relation in '+name
    if cue is not None and not intervals['clearly_narrow'][0]<=t<=intervals['clearly_narrow'][1]:
        return 'Instruction outside clearly narrow interval'
    if cue is not None and rel=='unobservable':return 'Instruction without visibility'
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--stage',choices=['preflight','first','rest'],required=True);a=p.parse_args()
    repo=Path(__file__).resolve().parents[1];root=a.root;card=json.loads((root/'CARD.json').read_text())
    write=lambda n,v:(root/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
    for name,h in json.loads((root/'FREEZE.json').read_text())['files'].items():
        if sha(repo/name)!=h:raise ValueError('Frozen file changed')
    packet=Path(card['packet_path']);manifest=json.loads((packet/'manifest.json').read_text())
    if sha(packet/'manifest.json')!=card['manifest_sha256'] or len(manifest['frames'])!=80:raise ValueError('Packet changed')
    if sha(card['reference_measurement_path'])!=card['reference_measurement_sha256']:raise ValueError('Cached reference changed')
    if sha(card['reference_image']['path'])!=card['reference_image']['sha256']:raise ValueError('Selected reference image changed')
    ref=json.loads(Path(card['reference_measurement_path']).read_text())['measurement']
    private=packet.parent
    def guard():
        elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(card['budget']['started_at_utc'])).total_seconds()
        if elapsed>3600:raise RuntimeError('Original60minute budget exhausted')
    guard()
    for frame in manifest['frames']:
        if sha(packet/frame['file'])!=frame['sha256']:raise ValueError('Frame changed')
    if (root/(a.stage+'-attempt.json')).exists():raise FileExistsError('No repeated stage')
    if a.stage!='preflight' and not (root/'preflight.json').exists():raise ValueError('Constructor check required')
    if a.stage=='rest' and json.loads((root/'first-review.json').read_text()).get('plausible') is not True:raise ValueError('First-frame review required')
    import mediapipe as mp
    import numpy as np
    from PIL import Image,ImageDraw
    if mp.__version__!=card['mediapipe']:raise ValueError('Runtime changed')
    for name,x in card['model_assets'].items():
        if sha(Path(mp.__file__).parent/name)!=x['sha256']:raise ValueError('Model changed')
    write(a.stage+'-attempt.json',dict(planned_process_calls=0 if a.stage=='preflight' else 1 if a.stage=='first' else 79))
    if a.stage=='preflight':
        with mp.solutions.pose.Pose(**card['configuration']):pass
        write('preflight.json',dict(initialized_and_closed=True,process_calls=0));return
    rows=[] if a.stage=='first' else json.loads((root/'trace.json').read_text())
    raw=[] if a.stage=='first' else json.loads((private/'raw-poses.json').read_text())
    if a.stage=='rest' and (len(rows)!=1 or (root/'STOP.json').exists()):raise ValueError('One successful first observation required')
    gate=StanceCueGate()
    for row in rows:
        if gate.update(row['source_pts_seconds'],row['prediction']['relationship'])!=row['emitted_cue']:raise ValueError('Prefix state differs')
    indices=[0] if a.stage=='first' else range(1,80)
    calls=len(raw)
    try:
        with mp.solutions.pose.Pose(**card['configuration']) as detector:
            for i in indices:
                guard()
                if calls>=81:raise RuntimeError('Pose-call cap')
                frame=manifest['frames'][i];im=Image.open(packet/frame['file']).convert('RGB')
                if im.size!=(854,470):raise ValueError('Native geometry differs')
                calls+=1;write('CALLS.json',dict(process_calls=calls))
                start=time.monotonic();result=detector.process(np.asarray(im));seconds=time.monotonic()-start
                points=None if not result.pose_landmarks else [[float(v.x),float(v.y),float(v.z),float(v.visibility)] for v in result.pose_landmarks.landmark]
                raw.append(dict(index=i,source_pts_seconds=frame['source_pts_seconds'],points=points))
                (private/'raw-poses.json').write_text(json.dumps(raw)+'\n')
                m=measure(points,im.size,card['rules']);prediction=compare(ref,m,card['rules']['relative_match_tolerance'])
                emitted=gate.update(frame['source_pts_seconds'],prediction['relationship'])
                row=dict(index=i,source_pts_seconds=frame['source_pts_seconds'],image_sha256=frame['sha256'],measurement=m,prediction=prediction,emitted_cue=emitted,process_seconds=seconds)
                rows.append(row);write('trace.json',rows)
                draw=ImageDraw.Draw(im)
                if points:
                    for j in REQUIRED:
                        x,y,_,v=points[j]
                        if 0<=x<=1 and 0<=y<=1:
                            x*=im.width;y*=im.height;draw.ellipse((x-3,y-3,x+3,y+3),fill='red')
                draw.rectangle((0,0,854,48),fill='black')
                draw.text((8,5),f"UCLA setup | source {frame['source_pts_seconds']:.3f}s | {prediction['relationship']}",fill='white')
                draw.text((8,25),'INSTRUCTION EVENT' if emitted else 'No new instruction',fill='yellow')
                im.save(private/(f'overlay-{i:03d}.png'))
                error=audit_frame(row,card['intervals'])
                if error:raise RuntimeError(error)
                print(json.dumps(dict(index=i,time=frame['source_pts_seconds'],relation=prediction['relationship'],cue=emitted)),flush=True)
        if a.stage=='rest':
            events=[r for r in rows if r['emitted_cue'] is not None]
            good=len(rows)==80 and len(events)==1
            write('BEHAVIOR.json',dict(passed=good,frames=len(rows),cue_events=events,pose_calls=calls))
            if not good:raise RuntimeError('Exactly one instruction required')
    except Exception as error:
        write('STOP.json',dict(error=str(error),process_calls=calls,processed_records=len(rows)));raise


if __name__=='__main__':main()
