"""Bounded static-pose sequence and explicit reference-band timing intervals."""
import argparse
import datetime
import hashlib
import json
import math
from pathlib import Path

from scripts.inspect_knee_landmarks import projected_angle, plot


def calibrated_bands(rows, *, maximum_gap=.101):
    angles=[r['projected_internal_angle_degrees'] for r in rows]
    if not angles or any(a is None or not math.isfinite(a) for a in angles):raise ValueError('Complete finite angle samples required')
    high=(angles[0]+angles[-1])/2
    low=min(angles)
    if high-low<20:raise ValueError('Insufficient observed range for calibration')
    return dict(reference_high_angle=high,reference_low_angle=low,
                standing_progress_threshold=.1,low_progress_threshold=.9,
                maximum_crossing_bracket_width_seconds=maximum_gap,
                calibration='mean endpoint angle and minimum observed angle; offline empirical anchors, not anatomical event truth')


def planned_frame_indices(stage, count, rows):
    if not 1<=count<=45:raise ValueError('Frame budget exceeded')
    if stage=='first':
        if rows:raise ValueError('First stage must be empty')
        return [0]
    if stage!='rest' or len(rows)!=1 or not rows[0].get('usable'):
        raise ValueError('One successful first sample required')
    return range(1,count)


def band_intervals(rows, card):
    times=[r['source_pts_seconds'] for r in rows]
    if len(rows)<6 or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError('Ordered dense samples required')
    high,low=card['reference_high_angle'],card['reference_low_angle']
    if high<=low:raise ValueError('Invalid reference amplitude')
    progress=[]
    for r in rows:
        angle=r['projected_internal_angle_degrees']
        if angle is None or r['minimum_visibility']<.6:raise ValueError('Unusable sample')
        progress.append((high-angle)/(high-low))
    upper,lower=card['standing_progress_threshold'],card['low_progress_threshold']
    if progress[0]>upper or progress[-1]>upper:raise ValueError('Section must bracket upper-band endpoints')
    events={}
    for name,threshold,direction in [('leave_upper',upper,1),('enter_lower',lower,1),('leave_lower',lower,-1),('return_upper',upper,-1)]:
        hits=[i for i in range(1,len(rows)) if (progress[i-1]<=threshold<progress[i] if direction==1 else progress[i-1]>threshold>=progress[i])]
        if len(hits)!=1:raise ValueError('Not one unambiguous crossing for '+name)
        i=hits[0];bounds=[times[i-1],times[i]]
        if bounds[1]-bounds[0]>card['maximum_crossing_bracket_width_seconds']:raise ValueError('Crossing bracket too wide')
        events[name]=dict(sample_indices=[i-1,i],time_interval_seconds=bounds)
    ids=[events[k]['sample_indices'][1] for k in events]
    if not ids[0]<=ids[1]<ids[2]<=ids[3]:raise ValueError('Unexpected phase order')
    def difference(a,b):
        start=events[a]['time_interval_seconds'];end=events[b]['time_interval_seconds']
        return [max(0.,end[0]-start[1]),end[1]-start[0]]
    return dict(events=events,descent_between_bands_seconds=difference('leave_upper','enter_lower'),
                lower_band_region_seconds=difference('enter_lower','leave_lower'),
                ascent_between_bands_seconds=difference('leave_lower','return_upper'),
                reference_band_cycle_seconds=difference('leave_upper','return_upper'),
                independent_timing_accuracy_measured=False,
                limits='Intervals bracket reference-band crossings only; lower-band residence is not a proven stationary pause. No suitable-speed or form verdict.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=['first','rest'],required=True)
    parser.add_argument('--root',type=Path,default=Path('benchmarks/training-runs/2026-11-03/knee-dense-timing-v1'))
    parser.add_argument('--private',type=Path,default=Path('benchmarks/private/knee-dense-timing-v1'))
    args=parser.parse_args();root=args.root
    private=args.private;packet=private/'packet'
    card=json.loads((root/'CARD.json').read_text());manifest=json.loads((packet/'manifest.json').read_text());runtime=json.loads((root/'runtime-preflight.json').read_text())
    count=card.get('frame_count',31);side=card.get('side','left')
    assert len(manifest['frames'])==count and runtime['initialized_and_closed']
    def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    def write(name,value):(root/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    def guard():
        if datetime.datetime.now(datetime.timezone.utc)>=datetime.datetime.fromisoformat(card['deadline_utc']):raise RuntimeError('Effort cap')
    for f in manifest['frames']:
        if sha(packet/f['file'])!=f['sha256']:raise ValueError('Changed input')
    identity=dict(runner_sha256=sha(__file__),card_sha256=sha(root/'CARD.json'),manifest_sha256=sha(packet/'manifest.json'),configuration=runtime['configuration'],assets=runtime['assets'])
    if args.stage=='first':
        if (root/'runner-contract.json').exists():raise FileExistsError('No repeated run')
        write('runner-contract.json',identity);rows=[]
    else:
        if json.loads((root/'runner-contract.json').read_text())!=identity:raise ValueError('Runner/input contract changed')
        rows=json.loads((root/'observations.json').read_text())
        if len(rows)!=1 or not rows[0].get('usable') or (root/'inference-stop.json').exists():raise ValueError('Not a first successful stage')
    indices=planned_frame_indices(args.stage,count,rows)
    import mediapipe as mp
    import numpy as np
    from PIL import Image
    assert mp.__version__==runtime['mediapipe']
    for name,h in runtime['assets'].items():
        if sha(Path(mp.__file__).parent/name)!=h:raise ValueError('Model changed')
    with mp.solutions.pose.Pose(**runtime['configuration']) as detector:
        for i in indices:
            guard();f=manifest['frames'][i];im=Image.open(packet/f['file']).convert('RGB')
            row=dict(index=i,source_pts_seconds=f['source_pts_seconds'],input_sha256=f['sha256'],status='attempted')
            rows.append(row);write('observations.json',rows)
            result=detector.process(np.asarray(im))
            if not result.pose_landmarks:
                row.update(status='no_pose',usable=False);write('observations.json',rows);write('inference-stop.json',dict(reason='no_pose',index=i));return
            pts=[[float(p.x),float(p.y),float(p.z),float(p.visibility)] for p in result.pose_landmarks.landmark]
            chain={'left':[23,25,27],'right':[24,26,28]}[side]
            angle=projected_angle(pts,*im.size,side);minimum=min(pts[j][3] for j in chain)
            row.update(status='completed',usable=angle is not None,points=pts,minimum_visibility=minimum,projected_internal_angle_degrees=angle)
            write('observations.json',rows)
            if angle is None:write('inference-stop.json',dict(reason='unusable_fixed_leg',index=i));return
    if args.stage=='first':
        plot(packet/manifest['frames'][0]['file'],rows[0]['points'],[side],private/'first-overlay.png',card.get('clip_name','Athletic dense timing')+' | first fixed-leg check')
    else:
        settings=calibrated_bands(rows) if card.get('calibration_mode')=='endpoint_min_v1' else card
        if card.get('calibration_mode')=='endpoint_min_v1':write('derived-calibration.json',settings)
        try:write('band-timing.json',band_intervals(rows,settings))
        except ValueError as e:write('timing-stop.json',dict(reason=str(e)))


if __name__=='__main__':main()
