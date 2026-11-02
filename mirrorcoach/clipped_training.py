"""B preflight: only admitted training-pool sections, with canonical source identity."""
import copy
import hashlib
import json
from pathlib import Path
from .training_segments import load_training_segments, resolve_media


def load_section_packet(path, authority_path, *, expected_authority_sha256, split='train'):
    authority=Path(authority_path)
    if hashlib.sha256(authority.read_bytes()).hexdigest()!=expected_authority_sha256:
        raise ValueError('Frozen source authority hash mismatch')
    roles={r['source_id']:r for r in json.loads(authority.read_text())['roles']}
    heldout={r['source_family_id'] for r in roles.values() if r['assigned_role']!='training_pool'}
    rows=load_training_segments(path,split=split,heldout_families=heldout,require_sections=True)
    for r in rows:
        role=roles.get(r['source_id'])
        if not role or role['assigned_role']!='training_pool' or role['source_family_id']!=r['source_family'] or role['sha256']!=r['source_sha256']:
            raise ValueError('Source not admitted by exact training authority identity')
        if r.get('task')=='pressure' or r.get('requested_intent') in {'pressure','pressure_query','foot_pressure_distribution'}:
            raise ValueError('Synthetic pressure task excluded from B')
    return rows


def attach_section_receipt(record, section, local_path):
    """Bind an already transferred Pi section; do not recut or infer timestamps."""
    if section.get('source_id') != record['source_id'] or section.get('source_sha256') != record['source_sha256']:
        raise ValueError('Section receipt source identity mismatch')
    if section.get('decode_ok') is not True:
        raise ValueError('Section lacks producer decode verification')
    result = copy.deepcopy(record)
    result['section_media'] = dict(path=str(local_path), sha256=section['section_sha256'],
        source_sha256=section['source_sha256'], source_start=section['source_start'],
        source_end=section['source_end'], duration_seconds=section['duration_seconds'],
        source_time_mapping=copy.deepcopy(section['source_time_mapping']))
    resolve_media(result, require_sections=True)
    return result
