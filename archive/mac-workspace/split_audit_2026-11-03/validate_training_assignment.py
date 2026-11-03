"""Require the frozen source-family role before any future optimizer update."""
import json
from pathlib import Path

def validate_examples(examples, registry):
    sources={e['source_id']:e for e in registry['roles']}
    held={e['source_family_id'] for e in registry['roles'] if e['assigned_role']!='training_pool'}
    for item in examples:
        e=item.get('record',item);sid=e['source_id']
        if sid not in sources:raise ValueError('Unknown source: '+sid)
        known=sources[sid]
        if known['assigned_role']!='training_pool' or known['source_family_id'] in held:
            raise ValueError('Nontraining source/family: '+sid)
    return len(examples)

if __name__=='__main__':
    import sys
    print(validate_examples(json.loads(Path(sys.argv[1]).read_text()),json.loads(Path(sys.argv[2]).read_text())))
