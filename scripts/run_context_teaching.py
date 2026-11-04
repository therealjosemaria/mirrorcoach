"""Frozen context-teaching evaluation using saved JSON only; no model runtime."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

from mirrorcoach.exercise_context_teaching import offer_instruction
from mirrorcoach.hip_back_guidance import measure, describe


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, record):
    with Path(path).open('x') as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', choices=['preflight', 'evaluate'], required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    root = args.root
    contract = json.loads((root/'CONTRACT.json').read_text())
    for name in ['TASK_FREEZE.json', 'CODE_LOCK.json']:
        for filename, expected in json.loads((root/name).read_text()).items():
            if sha(repo/filename) != expected:
                raise ValueError('Frozen task, inputs or implementation changed')
    protected = dict(contract['protected_files'])
    manifest = json.loads((repo/contract['legacy_protection_manifest']).read_text())
    protected.update(manifest['protected_files'])
    for filename, expected in protected.items():
        if sha(repo/filename) != expected:
            raise ValueError('Protected source, code or prior score changed')
    elapsed = (datetime.datetime.now(datetime.timezone.utc) -
               datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
    if elapsed > contract['maximum_elapsed_seconds']:
        raise RuntimeError('Original effort cap reached')
    observations = json.loads((root/'OBSERVATIONS.json').read_text())
    write(root/(args.stage+'-attempt.json'), dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                               new_model_calls=0))
    if args.stage == 'preflight':
        rules = json.loads((repo/'benchmarks/training-runs/2026-11-04/hip-back-guidance-v1/PLAN.json').read_text())['rules']
        rows = []
        for key, record in observations.items():
            values = []
            for item in record['raw_inputs']:
                path = repo/item['path']
                if sha(path) != item['sha256']:
                    raise ValueError('Saved raw pose changed')
                raw = json.loads(path.read_text())
                values.append(measure(raw['points'], raw['image_size'], rules))
            prediction = describe(values[0], values[1] if len(values) == 2 else None,
                                  rules, facing='image_left', guided_practice=True)
            identical = prediction == record['legacy_prediction']
            rows.append(dict(observation_id=key, legacy_case=record['legacy_case'], identical=identical))
        if len(rows) != 6 or not all(row['identical'] for row in rows):
            raise RuntimeError('Exact legacy case regression')
        write(root/'preflight.json', dict(legacy_predictions=rows, protected_files=len(protected),
                                         new_model_calls=0, training_updates=0))
        print(json.dumps(dict(legacy_predictions_identical=6, new_model_calls=0)))
        return
    if not (root/'preflight.json').exists():
        raise ValueError('Saved-case preflight required')
    cases = {row['id']: row for row in contract['cases']}
    order = contract['first_check'] + [key for key in cases if key not in contract['first_check']]
    rows = []
    for key in order:
        case = cases[key]
        observation = observations[case['observation_id']]['raw_visual_observation']
        prediction = offer_instruction(case['context'], observation)
        eligible = case['expected_eligible']
        passed = (prediction['eligible'] is eligible and prediction['cue'] == case['expected_cue'] and
                  prediction['visual_observation'] == observation and prediction['observed_correction'] is None and
                  prediction['instruction_purpose'] == (contract['instruction_type'] if eligible else None) and
                  prediction['source_ids'] == (contract['source_ids'] if eligible else []))
        rows.append(dict(case=key, observation_id=case['observation_id'], context=case['context'],
                         prediction=prediction, passed=passed))
        if not passed:
            write(root/'results.json', dict(status='failed_early', rows=rows,
                                           unrun=[k for k in order if k not in [r['case'] for r in rows]]))
            raise RuntimeError('Frozen policy case failed; stop')
    write(root/'results.json', dict(status='policy_pass', rows=rows, unrun=[]))
    print(json.dumps([dict(case=r['case'], eligible=r['prediction']['eligible'],
                           cue=r['prediction']['cue'], phase=r['prediction']['visual_observation']['phase'],
                           passed=r['passed']) for r in rows], indent=2))


if __name__ == '__main__':
    main()
