"""Check the DC-001 video admission contract; never certify label correctness.

The gate checks recorded provenance/review evidence, timing and split groups.
Human assertions still require source/annotation review. No network or ML imports.
"""
import argparse
import json
import math
from pathlib import Path
import re


def audit(manifest):
    errors = []
    clips = manifest.get('clips', [])
    if not clips:
        return ['No admitted motion clips']
    people, ids, hashes, groups = set(), set(), {}, {}
    for clip in clips:
        name = clip.get('id', '<missing id>')
        def reject(message):
            errors.append(f'{name}: {message}')
        if name == '<missing id>' or name in ids:
            reject('missing or duplicate clip id')
        ids.add(name)
        person, recording = clip.get('person_id'), clip.get('recording_id')
        if not person or not recording:
            reject('person and recording groups required')
        else:
            people.add(person)
        split = clip.get('split')
        if split not in ('train', 'validation', 'test', 'pilot'):
            reject('invalid split')
        for group in (('person', person), ('recording', recording)):
            if group[1]:
                if group in groups and groups[group] != split:
                    reject('person/recording crosses splits')
                groups[group] = split
        digest = clip.get('sha256', '')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            reject('valid media SHA256 required')
        elif digest in hashes:
            reject('duplicate media SHA256')
        else:
            hashes[digest] = name
        permission = clip.get('permission', {})
        if permission.get('training') != 'allowed' or not permission.get('evidence'):
            reject('documented training permission required')
        if not clip.get('source_url'):
            reject('source URL required')
        duration = clip.get('duration_seconds')
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
            reject('positive finite duration required')
            continue
        if clip.get('timing_basis') != 'verified_source_timestamps':
            reject('verified source timing required for tempo')
        if not clip.get('quality_review', {}).get('reviewer'):
            reject('orientation/crop/visibility review required')
        annotations = clip.get('annotations', {})
        for kind in ('phases', 'repetitions', 'faults'):
            section = annotations.get(kind, {})
            review = section.get('review', {})
            if review.get('status') != 'verified' or not review.get('reviewer') or not review.get('evidence'):
                reject(f'{kind} review unresolved')
            # An explicit empty list is distinct from missing annotations.
            intervals = section.get('intervals')
            if not isinstance(intervals, list):
                reject(f'{kind} interval list required')
                continue
            for interval in intervals:
                start, end = interval.get('start'), interval.get('end')
                if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (start, end)):
                    reject(f'{kind} invalid interval timestamps')
                elif not 0 <= start < end <= duration:
                    reject(f'{kind} interval outside clip')
            if kind == 'faults' and not section.get('reviewed_fault_types'):
                reject('fault taxonomy review required, including negative examples')
    if len(people) < manifest.get('minimum_people', 4):
        errors.append('Independent-person coverage below required minimum')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    errors = audit(json.loads(args.manifest.read_text()))
    print(json.dumps({'ready_for_reviewed_video_training': not errors,
                      'errors': errors, 'limits': 'Checks recorded evidence, not truth of labels, identity, rights or footage.'}, indent=2))
    raise SystemExit(1 if errors else 0)


if __name__ == '__main__':
    main()
