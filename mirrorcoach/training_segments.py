"""Explicit, source-grounded training ranges. Full source videos are provenance only."""
import hashlib
import json
import math
from pathlib import Path
import subprocess

ROLES = {'positive_demonstration', 'setup', 'rest_transition'}


def validate_segment(record, *, split='development', heldout_families=()):
    """Fail closed; callers must supply an admitted-only manifest, never raw candidates."""
    if record.get('selection_state') != 'admitted' or record.get('role') not in ROLES:
        raise ValueError('Segment is unreviewed, excluded or not admitted')
    if record.get('split') != split or split in {'validation', 'test', 'finaltest', 'final_test', 'development_diagnostic', 'development_evaluation'}:
        raise ValueError('Training split mismatch or heldout range')
    if not record.get('source_family') or record['source_family'] in heldout_families:
        raise ValueError('Missing family or heldout family')
    for key in ('source_id', 'source_path', 'source_sha256', 'exercise', 'variant', 'phase', 'visible_applicability'):
        if not record.get(key):
            raise ValueError('Missing segment evidence: ' + key)
    start, end, duration = (record.get(k) for k in ('start', 'end', 'source_duration'))
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (start, end, duration)) or not 0 <= start < end <= duration:
        raise ValueError('Empty, nonfinite or out-of-bounds source range')
    target = record.get('target')
    if not isinstance(target, dict) or not target or not target.get('activity'):
        raise ValueError('Missing matched target')
    if target.get('intent') != record.get('requested_intent') or not target.get('intent'):
        raise ValueError('Target does not match explicitly requested intent')
    cue = target.get('cue')
    if cue is not None:
        if not isinstance(cue, str) or not cue.strip():
            raise ValueError('Invalid cue')
        captions = {s['id']: s for s in record.get('caption_segments', [])}
        supports = record.get('instruction_support', [])
        if not supports:
            raise ValueError('Cue lacks source support')
        for support in supports:
            source = captions.get(support.get('segment_id'))
            text = support.get('text', '')
            if not source or not text or text not in source['text'] or len(text.split()) > 25:
                raise ValueError('Unsupported cue attribution')
    return record



def resolve_media(record, *, require_sections=False):
    """Resolve canonical source coordinates to verified local section coordinates.

    Never open or fetch the original source when section_media is supplied.
    video_offset_seconds is measured by the Pi producer, not inferred from the
    requested source_start. Audio has its own offset and must not reuse video's.
    """
    section = record.get('section_media')
    if section is None:
        if require_sections:
            raise ValueError('Section-only loading required; full source refused')
        return dict(path=record['source_path'], sha256=record['source_sha256'],
                    start=record['start'], end=record['end'], offset=0.0, kind='source')
    if not isinstance(section, dict) or not section.get('path'):
        raise ValueError('Missing local section media')
    if section.get('source_sha256') != record['source_sha256']:
        raise ValueError('Section refers to another source hash')
    if not isinstance(section.get('sha256'), str) or len(section['sha256']) != 64 or any(c not in '0123456789abcdef' for c in section['sha256']):
        raise ValueError('Missing section file hash')
    mapping = section.get('source_time_mapping', {})
    values = [section.get('source_start'), section.get('source_end'),
              section.get('duration_seconds'), mapping.get('video_offset_seconds')]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
        raise ValueError('Missing or nonfinite source-to-section mapping')
    lo, hi, duration, offset = values
    if not 0 <= lo < hi <= record['source_duration'] or not lo <= record['start'] < record['end'] <= hi or duration <= 0:
        raise ValueError('Selected source range outside section provenance')
    start, end = record['start'] - offset, record['end'] - offset
    if not 0 <= start < end <= duration:
        raise ValueError('Selected source range outside actual section coverage')
    return dict(path=section['path'], sha256=section['sha256'], start=start, end=end,
                offset=offset, kind='section', mapping=mapping)


def source_time_to_section_time(record, source_seconds, *, stream='video'):
    """Translate transcript/video source time using the producer's stream offset."""
    media = resolve_media(record, require_sections=True)
    if stream not in {'video', 'audio'}:
        raise ValueError('Unknown media stream')
    offset = media['mapping'].get(stream + '_offset_seconds')
    if isinstance(source_seconds, bool) or not isinstance(source_seconds, (int, float)) or not math.isfinite(source_seconds) or isinstance(offset, bool) or not isinstance(offset, (int, float)) or not math.isfinite(offset):
        raise ValueError('Missing stream-specific source mapping')
    return source_seconds - offset


def load_training_segments(path, *, split='development', heldout_families=(), verify_media=True, require_sections=False):
    records = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    if not records:
        raise ValueError('Empty admitted manifest')
    seen, checked = set(), set()
    for record in records:
        validate_segment(record, split=split, heldout_families=heldout_families)
        if not record.get('id') or record['id'] in seen:
            raise ValueError('Missing or duplicate segment ID')
        seen.add(record['id'])
        media = resolve_media(record, require_sections=require_sections)
        source = Path(media['path'])
        identity = (str(source.resolve()), media['sha256'])
        if verify_media and identity not in checked:
            h = hashlib.sha256()
            with source.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    h.update(block)
            if h.hexdigest() != media['sha256']:
                raise ValueError('Media hash mismatch')
            checked.add(identity)
    return records


def decode_segment(record, *, num_frames=16, max_side=384, ffmpeg='ffmpeg', ffprobe='ffprobe'):
    """Seek only the admitted range; return RGB frames in memory, no clip copies.

    Nominal frame times are sample-bin centers, not exact movement phase boundaries.
    The caller supplies the resulting fps/duration to its native-video processor.
    """
    validate_segment(record, split=record.get('split'))
    if not 2 <= num_frames <= 32 or not 16 <= max_side <= 1024:
        raise ValueError('Invalid bounded sampling budget')
    media = resolve_media(record)
    info = json.loads(subprocess.check_output([ffprobe, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', media['path']], text=True))['streams'][0]
    ratio = max_side / max(info['width'], info['height'])
    width = max(2, round(info['width'] * ratio / 2) * 2)
    height = max(2, round(info['height'] * ratio / 2) * 2)
    duration = record['end'] - record['start']
    fps = num_frames / duration
    # Pi mapping is raw section video PTS, not time relative to container start.
    seek_options = ['-seek_timestamp', '1'] if media['kind'] == 'section' else []
    command = [ffmpeg, '-nostdin', '-v', 'error', *seek_options, '-ss', str(media['start']), '-t', str(duration), '-i', media['path'], '-vf', f'fps={fps},scale={width}:{height}', '-frames:v', str(num_frames), '-an', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    raw = subprocess.check_output(command)
    size = width * height * 3
    if len(raw) != num_frames * size:
        raise ValueError('Incomplete range decode; never pad or substitute source frames')
    return dict(frames=[raw[i*size:(i+1)*size] for i in range(num_frames)], media_kind=media['kind'], media_path=media['path'], media_start=media['start'], media_end=media['end'], source_to_media_offset_seconds=media['offset'], nominal_media_times=[media['start']+(i+.5)/fps for i in range(num_frames)], width=width, height=height, fps=fps, duration=duration, nominal_source_times=[record['start']+(i+.5)/fps for i in range(num_frames)], sampling_uncertainty='nominal bins and codec/frame-rate quantization;not exact phase boundaries')
