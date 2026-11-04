"""Prepare only frozen reference review frames on the Pi; no pose/model calls."""
from pathlib import Path
import hashlib
import io
import json
import subprocess
import sys


def validate(plan):
    rows = plan['sources']
    assert len(rows) == plan['max_sources'] == 12
    assert len({r['source_id'] for r in rows}) == 12
    for row in rows:
        assert row['batch_role'] == 'reference_development'
        assert row['assigned_role'] == 'training_pool'
        ranges = row['review_ranges_seconds']
        assert all(0 <= lo < hi <= row['source_duration'] for lo, hi in ranges)
        assert sum(hi-lo for lo, hi in ranges) <= 30.000001
        assert len(row['sample_times_seconds']) <= plan['max_frames_per_source'] == 6
        assert all(any(lo <= t <= hi for lo, hi in ranges) for t in row['sample_times_seconds'])
    return rows


def prepare(plan, out):
    from PIL import Image, ImageDraw
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for row in validate(plan):
        sheet = Image.new('RGB', (960, 460), 'white')
        draw = ImageDraw.Draw(sheet)
        draw.text((8, 5), row['display_name'][:125], fill='black')
        frames = []
        for n, t in enumerate(row['sample_times_seconds']):
            raw = subprocess.check_output([
                'ffmpeg', '-v', 'error', '-ss', str(t), '-i', row['video_path'],
                '-frames:v', '1', '-vf', 'scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2',
                '-f', 'image2pipe', '-vcodec', 'mjpeg', '-q:v', '3', '-threads', '1', '-'])
            image = Image.open(io.BytesIO(raw)); image.load()
            assert image.size == (320, 180)
            pos = ((n % 3)*320, 35+(n // 3)*210)
            sheet.paste(image, pos)
            draw.text((pos[0]+5, pos[1]+183), f'Source {t:.3f}s', fill='black')
            frames.append({'source_seconds': t, 'encoded_sha256': hashlib.sha256(raw).hexdigest()})
        path = out/(row['source_id']+'-review.jpg')
        sheet.save(path, quality=90)
        records.append({'source_id': row['source_id'], 'sheet_path': str(path),
                        'sheet_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                        'frames': frames})
    return {'sources': records, 'frame_count': sum(len(r['frames']) for r in records),
            'new_pose_calls': 0, 'training_updates': 0}


if __name__ == '__main__':
    plan = json.load(sys.stdin)
    result = prepare(plan, sys.argv[1])
    output = Path(sys.argv[1])/'REVIEW_PACKET.json'
    output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
