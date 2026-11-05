"""Assemble and verify frozen source-only rows; never perform inference."""
from pathlib import Path
import hashlib,json
from PIL import Image

ROOT=Path(__file__).resolve().parents[5]
P=ROOT/'benchmarks/training-runs/2026-11-06/reference-posture-run-v1/preparation'
PRIVATE=ROOT/'benchmarks/private/reference-posture-run-v1/preparation'

def main():
    split={r['source_id']:r for r in json.loads((ROOT/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text())['roles']}
    lock=json.loads((P/'ADDITIONAL_FRAME_LABEL_LOCK.json').read_text())
    contacts={r['source_id']:r for r in json.loads((PRIVATE/'targeted/CONTACTS.json').read_text())['records']}
    rows=list(json.loads((P/'EARLY2_PACKET.json').read_text())['rows'])
    for sid,info in lock['source_selection'].items():
        for idx,position in info['frames']:
            receipt=contacts[sid]['frames'][idx]; path=PRIVATE/'selected-native'/sid/f'{idx:02}.png'
            digest=hashlib.sha256(path.read_bytes()).hexdigest();assert digest==receipt['sha256']
            im=Image.open(path).convert('RGB');assert list(im.size)==receipt['size'];src=split[sid]
            rows.append(dict(id=f'{sid}-targeted-{idx:02}',source_id=sid,family=src['source_family_id'],source_role='training_pool',fit_role=info['fit_role'],position=position,context=lock['context'],facing=info['facing'],image_path=str(path),image_sha256=digest,rgb_sha256=hashlib.sha256(im.tobytes()).hexdigest(),size=list(im.size),transform=dict(native_size_wh=list(im.size),crop_xywh_native=[0,0,im.width,im.height],scale_xy=[1,1],pad_left_top=[0,0],rotation_degrees=0,inverse_pixel_transform=[[1,0,0],[0,1,0],[0,0,1]]),source_seconds=receipt['requested_source_seconds'],source_timestamp_basis='Requested source-clock ffmpeg seek; native PTS not independently asserted. Image hash identifies exact input.',source_sha256=src['sha256'],model_exposure=src.get('model_exposure',{}),preparation_exposure=src.get('preparation_exposure',{}),review_note='Full-person near-side unloaded squat source pixels reviewed before candidate pose output.',label_basis='Human source-pixel review; position label not derived from landmarks.'))
    families={r['family'] for r in rows};roles={role:{r['family'] for r in rows if r['fit_role']==role} for role in ['fit','calibration']}
    assert not roles['fit']&roles['calibration']
    assert len(families)<=20 and len({r['id'] for r in rows})==len(rows)
    for sid in {r['source_id'] for r in rows}:
        sr=[r for r in rows if r['source_id']==sid];assert len(sr)<=18
        for label,cap in [('standing',8),('bottom',8),('neutral',2)]:assert sum(r['position']==label for r in sr)<=cap
    for r in rows:assert hashlib.sha256(Path(r['image_path']).read_bytes()).hexdigest()==r['image_sha256']
    size=sum(Path(r['image_path']).stat().st_size for r in rows);assert size<50*1024*1024
    passed=len(roles['fit'])>=8 and len(roles['calibration'])>=4
    out=dict(status='FROZEN_SOURCE_PACKET' if passed else 'FROZEN_SOURCE_PACKET_MINIMUM_NOT_MET',rows=rows,frame_count=len(rows),source_family_count=len(families),fit_families=len(roles['fit']),calibration_families=len(roles['calibration']),packet_bytes=size,new_pose_calls_by_preparation_worker=0,minimum_source_gate_pass=passed)
    (P/'COMBINED_PACKET.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='rows'})

if __name__=='__main__':main()
