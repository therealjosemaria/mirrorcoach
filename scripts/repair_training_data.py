"""Rebuild reviewed training data from immutable control data plus compact overlay."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mirrorcoach.training_repair import validate_repaired_examples


def rebuild(control, original_split, overlay, roles):
    rows = {e['id']: e for e in control}
    for record in original_split:
        if record.get('split') == 'train' and record.get('activity_state') == 'squat_hold_instruction':
            for task in ('coach', 'pressure'):
                key = record['id'] + '-' + task
                if key not in rows:
                    rows[key] = dict(id=key,kind='replay',record=record,task=task,restored_hold=True)
    result = []
    for change in overlay:
        if change['example_id'] not in rows:
            raise ValueError('Overlay references unknown original example')
        e = copy.deepcopy(rows[change['example_id']])
        if e['kind'] != change['kind'] or bool(e.get('restored_hold')) != change['restored_hold']:
            raise ValueError('Overlay lineage mismatch')
        e['record']['phase'] = change['repaired_phase']
        e['repair'] = copy.deepcopy(change['repair'])
        result.append(e)
    return validate_repaired_examples(result, roles)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('control','original-split','overlay','family-split','output','expected-control-sha256','expected-output-sha256'):
        parser.add_argument('--'+name,required=True)
    a=parser.parse_args();control=Path(a.control)
    if hashlib.sha256(control.read_bytes()).hexdigest()!=a.expected_control_sha256:
        raise ValueError('Control snapshot identity mismatch')
    data=rebuild(json.loads(control.read_text()),json.loads(Path(a.original_split).read_text()),json.loads(Path(a.overlay).read_text()),json.loads(Path(a.family_split).read_text())['roles'])
    raw=(json.dumps(data,indent=2)+'\n').encode()
    if hashlib.sha256(raw).hexdigest()!=a.expected_output_sha256:
        raise ValueError('Reconstructed output identity mismatch')
    p=Path(a.output)
    if p.exists():
        if p.read_bytes()!=raw:raise ValueError('Refuse to overwrite different output')
    else:p.write_bytes(raw)
    print(json.dumps(dict(rows=len(data),sha256=hashlib.sha256(raw).hexdigest(),path=str(p))))

if __name__=='__main__':main()
