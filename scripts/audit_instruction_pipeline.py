"""Audit selected existing packets and render review sheets; no model/optimizer."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

from mirrorcoach.pipeline_audit import audit_unit, verify_source


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked_member(archive, member, expected):
    name = PurePosixPath(member)
    if name.is_absolute() or '..' in name.parts:
        raise ValueError('Unsafe selected frame member')
    item = archive.getmember(str(name))
    if not item.isfile() or item.size > 2 * 1024**2:
        raise ValueError('Only bounded regular frame files admitted')
    with archive.extractfile(item) as stream:
        data = stream.read(item.size + 1)
    if len(data) != item.size or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Selected frame bytes do not match packet')
    return data


def ordinal_member(unit_id, index):
    if not unit_id or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in unit_id):
        raise ValueError('Safe packet unit id required')
    if type(index) is not int or index < 0:
        raise ValueError('Nonnegative selection index required')
    return f'{unit_id}/frame-{index + 1:02d}.jpg'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selection', type=Path, required=True)
    p.add_argument('--authority', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--private-dir', type=Path, required=True)
    a = p.parse_args()
    selection = json.loads(a.selection.read_text()); authority = json.loads(a.authority.read_text())
    if sha(a.authority) != selection['authority_sha256']:
        raise ValueError('Authority identity changed')
    prepared = []; source_ids = set(); count = 0
    for packet_spec in selection['packets']:
        path = Path(packet_spec['path'])
        if sha(path) != packet_spec['sha256']:
            raise ValueError('Selected packet identity changed')
        if 'frame_bundle' in packet_spec and sha(packet_spec['frame_bundle']) != packet_spec['frame_bundle_sha256']:
            raise ValueError('Delivered frame bundle identity changed')
        packet = json.loads(path.read_text()); units = {u['unit_id']: u for u in packet['units']}
        for uid in packet_spec['unit_ids']:
            unit = units[uid]; verify_source(unit, authority)
            count += 1; source_ids.add(unit['source_id'])
            try:
                record = audit_unit(unit, authority)
            except ValueError as exc:
                record = {'unit_id': uid, 'source_id': unit['source_id'], 'target': unit['target'],
                          'training_ready': False, 'issues': ['invalid_reviewed_timing'], 'timing_error': str(exc),
                          'visual_review_status': 'pending'}
            record.update(packet_id=packet_spec['id'], packet_sha256=packet_spec['sha256'],
                          input_status=packet_spec['input_status'], evidence_origin='existing_checked_Pi_delivery')
            prepared.append((packet_spec, unit, record))
    if count > 30 or len(source_ids) > 16:
        raise ValueError('Audit scope exceeded')
    from PIL import Image, ImageDraw, ImageFont
    a.private_dir.mkdir(parents=True, exist_ok=True)
    font_path = '/System/Library/Fonts/Supplemental/Arial.ttf'
    font = ImageFont.truetype(font_path, 16) if Path(font_path).exists() else ImageFont.load_default()
    output = []; payload = 0
    for spec, unit, record in prepared:
        source_frames = []
        if 'control_streams' in unit:
            streams = [unit['control_streams'][0], unit['treatment_streams'][1]]
            for stream in streams:
                for frame in stream['frames']:
                    path = Path(spec['frame_root']) / frame['path']
                    data = path.read_bytes()
                    if hashlib.sha256(data).hexdigest() != frame['sha256']:
                        raise ValueError('Changed delivered frame')
                    source_frames.append((frame, data, stream['view']))
        else:
            with tarfile.open(spec['frame_bundle']) as archive:
                for index, frame in enumerate(unit['training_input']['frames']):
                    member = ordinal_member(unit['unit_id'], index)
                    data = checked_member(archive, member, frame['sha256'])
                    source_frames.append((dict(frame, audit_bundle_member=member), data, 'delivered_source_frame'))
        canvas = Image.new('RGB', (1536, 90 + 290 * ((len(source_frames) + 3) // 4)), '#eceff1')
        draw = ImageDraw.Draw(canvas)
        draw.text((10, 8), spec['id'] + ': ' + unit['unit_id'], fill='black', font=font)
        draw.text((10, 32), 'TARGET PROPOSAL: ' + str(unit['target']['cue'])[:150], fill='black', font=font)
        draw.text((10, 56), 'AUDIT ONLY: ' + spec['input_status'] + '; timestamps are original source time', fill='black', font=font)
        evidence = []; pixels = set()
        for index, (frame, data, view) in enumerate(source_frames):
            payload += len(data)
            with Image.open(io.BytesIO(data)) as original:
                image = original.convert('RGB'); width, height = image.size
            pixel_hash = hashlib.sha256(image.tobytes()).hexdigest(); pixels.add(pixel_hash)
            image.thumbnail((378, 250))
            x = (index % 4) * 384 + (384 - image.width) // 2; y = 90 + (index // 4) * 290
            canvas.paste(image, (x, y))
            draw.text(((index % 4) * 384 + 8, y + 252), f'{frame["source_pts_seconds"]:.3f}s | {view}', fill='black', font=font)
            evidence.append({'sha256': frame['sha256'], 'pixel_sha256': pixel_hash,
                             'source_pts_seconds': frame['source_pts_seconds'], 'view': view, 'width': width, 'height': height,
                             'original_packet_path': frame['path'], 'bundle_member': frame.get('audit_bundle_member')})
        sheet = a.private_dir / (spec['id'] + '--' + unit['unit_id'] + '.jpg')
        canvas.save(sheet, quality=90)
        record.update(review_sheet=str(sheet), review_sheet_sha256=sha(sheet),
                      delivered_frames=evidence, unique_frame_rasters=len(pixels),
                      reviewed_supplied_frames=len(evidence),
                      raw_transcript_path=unit.get('raw_transcript_path', unit.get('source_instruction', {}).get('raw_transcript_path')),
                      raw_transcript_sha256=unit.get('raw_transcript_sha256', unit.get('source_instruction', {}).get('raw_transcript_sha256')),
                      source_unit_evidence_sha256=hashlib.sha256(json.dumps(unit, sort_keys=True).encode()).hexdigest())
        output.append(record)
    if sum(p.stat().st_size for p in a.private_dir.glob('*.jpg')) > 40 * 1024**2:
        raise ValueError('Review derivative budget exceeded')
    report = {'records': output, 'summary': {'audit_records': len(output), 'source_recordings': len(source_ids),
              'delivered_frame_references': sum(len(r['delivered_frames']) for r in output),
              'local_frame_bytes_read_including_reuse': payload, 'model_calls': 0, 'optimizer_updates': 0,
              'training_ready_records': 0}, 'authority_sha256': selection['authority_sha256'],
              'limits': 'Review sheets arrange existing delivered frames only; metadata checks are not a semantic review or a new student preprocessing run.'}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report['summary'], indent=2))


if __name__ == '__main__':
    main()
