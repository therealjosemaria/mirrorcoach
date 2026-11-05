"""Adapt frozen source pixels to infer_packet schema; never performs inference."""
import argparse
import hashlib
import json
from pathlib import Path

CONTEXT = 'unloaded-bodyweight-nearside-bottom-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_packet(panel, facing, split, *, verify_images=True):
    roles={r['source_id']:r for r in split['roles']}
    rows=[]
    for case in panel['records']:
        if not case['admitted']:
            continue
        role=roles[case['source_id']]
        direction=facing['records'][case['id']]
        if (role['assigned_role']!='validation' or case['assigned_role']!='validation'
                or role['source_family_id']!=case['family_id']
                or role['sha256']!=case['source_video_sha256']
                or direction['family_id']!=case['family_id']
                or direction['assigned_role']!='validation'
                or direction['source_id']!=case['source_id']
                or direction['reviewed_input_sha256']!=case['encoded_sha256']):
            raise ValueError('Official source role/family/image identity mismatch')
        if direction['facing'] not in ('image_left','image_right'):
            raise ValueError('Explicit source-pixel facing required')
        path=Path(case['local_image_path'])
        if verify_images and sha(path)!=case['encoded_sha256']:
            raise ValueError('Frozen image changed')
        x,y,w,h=case['crop_xywh_native']
        if case['input_size']!=[w,h]:
            raise ValueError('Packet permits declared native crops only, no unrecorded resize')
        row=dict(id=case['id'],source_id=case['source_id'],family=case['family_id'],
                 source_role=role['assigned_role'],fit_role='evaluation',
                 position=case['position'],context=CONTEXT,facing=direction['facing'],
                 image_path=str(path),image_sha256=case['encoded_sha256'],
                 rgb_sha256=case['rgb_sha256'],size=case['input_size'],
                 source_seconds=case['source_seconds'],source_sha256=case['source_video_sha256'],
                 model_exposure=case['model_exposure'],source_admitted=True,
                 expected_outcome=case['expected_outcome'],score_posture=case['score_posture'],
                 transform=dict(native_size_wh=case['native_size'],crop_xywh_native=[x,y,w,h],
                                scale_xy=[1,1],pad_left_top=[0,0],rotation_degrees=0,
                                meaning='Native decoded source grid, fixed declared crop only; no resize, rotation or padding.'),
                 review_note=case['source_review_note'],facing_review=direction)
        if 'actor_bbox_xywh' in direction:
            row['actor_bbox_xywh']=direction['actor_bbox_xywh']
            row['actor_bbox_method']=direction['actor_bbox_method']
            row['actor_identity_guard_limit']=direction['identity_guard_limit']
        rows.append(row)
    if len(rows)!=46 or len({r['id'] for r in rows})!=46:
        raise ValueError('Frozen 46 admitted input identities required')
    positives=[r for r in rows if r['expected_outcome']=='affirmation']
    if len(positives)!=24 or len({r['family'] for r in positives})!=4:
        raise ValueError('Frozen 24 positive bottoms/four families required')
    if any(sum(r['source_id']==source for r in rows)>12 for source in {r['source_id'] for r in rows}):
        raise ValueError('Validation source-frame cap exceeded')
    return dict(status='FROZEN_VALIDATION_PACKET_NO_INFERENCE',context=CONTEXT,
                frame_count=46,accepted_bottom_denominator=24,
                source_family_count=4,fit_or_calibration_use_prohibited=True,
                new_pose_calls_by_adapter=0,new_fits=0,rows=rows,
                direction_pairs=panel['direction_pairs'],
                actor_guard_warning='School box is approximate and overlaps teacher; runtime ignores identity boxes unless separately guarded.',
                excluded_source_images=10)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--panel',type=Path,required=True)
    p.add_argument('--facing',type=Path,required=True)
    p.add_argument('--split',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    panel=json.loads(args.panel.read_text());facing=json.loads(args.facing.read_text())
    if facing['source_panel_sha256']!=sha(args.panel):
        raise ValueError('Facing file does not bind this frozen panel')
    if panel['official_split_sha256']!=sha(args.split):
        raise ValueError('Official split changed')
    packet=build_packet(panel,facing,json.loads(args.split.read_text()))
    packet.update(source_panel_sha256=sha(args.panel),facing_sha256=sha(args.facing),
                  official_split_sha256=sha(args.split))
    with args.output.open('x') as f:
        json.dump(packet,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(output=str(args.output),sha256=sha(args.output),images=46,
                          accepted_bottom_denominator=24,new_pose_calls=0)))


if __name__=='__main__':
    main()
