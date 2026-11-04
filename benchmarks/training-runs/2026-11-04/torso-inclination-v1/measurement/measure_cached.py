"""Reuse existing projected torso angle on explicit static2D cached points only."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from scripts.audit_squat_motion import features, MIN_VISIBILITY

TORSO=(11,12,23,24)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect_angle(points,size,transform,facing,coordinate_space):
    if coordinate_space!='normalized_image_static2d':raise ValueError('Explicit static2D image coordinates required')
    if facing not in ('image_left','image_right'):raise ValueError('Explicit side-view facing required')
    if len(points)!=33 or len(size)!=2 or min(size)<=0:raise ValueError('Full pose and dimensions required')
    if any(len(p)!=4 or not all(math.isfinite(v) for v in p) for p in points):raise ValueError('Finite full pose required')
    if not all(0<=points[i][j]<=1 for i in TORSO for j in (0,1)):raise ValueError('Required image points outside frame')
    w,h=size
    delivered=features(points,w,h)['torso_degrees_from_image_vertical']
    native_w,native_h=transform['native_size_wh'];sx,sy=transform['scale_xy'];pad_x,pad_y=transform['pad_left_top'];crop_x,crop_y=transform['crop_xywh_native'][:2]
    if min(native_w,native_h,sx,sy)<=0 or not all(math.isfinite(v) for v in (native_w,native_h,sx,sy,pad_x,pad_y,crop_x,crop_y)):
        raise ValueError('Finite positive native geometry/scales required')
    native=copy.deepcopy(points)
    for p in native:
        p[0]=((p[0]*w-pad_x)/sx+crop_x)/native_w
        p[1]=((p[1]*h-pad_y)/sy+crop_y)/native_h
    if not all(0<=native[i][j]<=1 for i in TORSO for j in (0,1)):raise ValueError('Required native points outside source')
    corrected=features(native,native_w,native_h)['torso_degrees_from_image_vertical']
    shoulder=[sum(native[i][j] for i in (11,12))/2*[native_w,native_h][j] for j in (0,1)]
    hip=[sum(native[i][j] for i in (23,24))/2*[native_w,native_h][j] for j in (0,1)]
    if math.dist(shoulder,hip)<=1e-8:raise ValueError('Degenerate projected torso')
    return dict(delivered_signed_degrees_from_image_vertical=delivered,
        native_signed_degrees_from_image_vertical=corrected,
        native_forward_positive_degrees=None if corrected is None else corrected*(-1 if facing=='image_left' else 1),
        native_absolute_inclination_degrees=None if corrected is None else abs(corrected),
        minimum_required_visibility=min(points[i][3] for i in TORSO),
        existing_measurement_visibility_gate=MIN_VISIBILITY,
        native_shoulder_midpoint_xy_pixels=shoulder,native_hip_midpoint_xy_pixels=hip,
        selected_points_normalized_image={str(i):points[i] for i in TORSO},
        source_coordinate_space=coordinate_space,used_world_coordinates=False,
        gravity_or_camera_roll_correction=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);a=p.parse_args();root=a.root
    repo=Path(__file__).resolve().parents[5]
    packet=json.loads((root/'INPUTS.json').read_text())
    if len(packet['observations'])>20:raise ValueError('Cached-observation cap')
    for path,h in packet['protected_files'].items():
        if sha(repo/path)!=h:raise ValueError('Frozen input changed: '+path)
    rows=[]
    for item in packet['observations']:
        raw=json.loads((repo/item['raw_path']).read_text())
        if raw['image_sha256']!=item['image_sha256'] or raw['image_size']!=item['image_size'] or raw['source_pts_seconds']!=item['source_pts_seconds']:
            raise ValueError('Cached input identity mismatch')
        if sha(repo/item['image_path'])!=item['image_sha256']:raise ValueError('Source image changed')
        result=inspect_angle(raw['points'],item['image_size'],item['transform'],item['facing'],item['coordinate_space'])
        rows.append(dict(**item,**result))
    with (root/'MEASUREMENTS.json').open('x') as f:json.dump(dict(observations=rows,new_model_calls=0,training_updates=0,coaching_decisions=0),f,indent=2)
    print(json.dumps([dict(id=r['id'],source_pts_seconds=r['source_pts_seconds'],angle=r['native_forward_positive_degrees'],visibility=r['minimum_required_visibility']) for r in rows]))


if __name__=='__main__':main()
