"""One real cached observation and two declared synthetic direction controls."""
import datetime
import hashlib
import importlib.util
import json
import math
from pathlib import Path

from mirrorcoach.torso_inclination import feedback_for


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root = Path(__file__).resolve().parent
    repo = root.parents[3]
    contract = json.loads((root/'CONTRACT.json').read_text())
    elapsed = (datetime.datetime.now(datetime.timezone.utc) -
               datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds()
    if elapsed > contract['maximum_seconds']:
        raise RuntimeError('Original twenty-minute budget reached')
    for name in ['PROTECTED.json', 'CODE_LOCK.json']:
        for path, expected in json.loads((root/name).read_text()).items():
            if sha(repo/path) != expected:
                raise ValueError('Frozen file changed: '+path)

    def write(name, value):
        with (root/name).open('x') as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write('\n')

    write('RUN_ATTEMPT.json', dict(new_model_calls=0, real_cases=1, synthetic_controls=2))
    helper_path = root.parent/'torso-inclination-v1/measurement/measure_cached.py'
    spec = importlib.util.spec_from_file_location('cached_inclination', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    criterion = contract['criterion']
    current = contract['current']
    raw = json.loads((repo/current['raw_path']).read_text())
    result = helper.inspect_angle(raw['points'], current['image_size'],
                                  current['transform'], current['facing'],
                                  current['coordinate_space'])
    measured = result['native_forward_positive_degrees']
    if not math.isclose(measured, current['native_forward_positive_degrees'], abs_tol=1e-10):
        raise ValueError('Cached angle identity differs')
    context = {key: criterion[key] for key in ['exercise', 'view_context', 'position_context']}
    rows = []
    for case in contract['cases']:
        angle = measured if case['kind'] == 'real_exposed_positive' else (
            criterion['target_degrees'] + case['offset_from_reference_degrees'])
        prediction = feedback_for(angle, criterion, **context)
        expected_message = criterion['affirmation'] if case['expected'] == 'affirmation' else criterion['excess_forward_adjustment']
        passed = prediction['outcome'] == case['expected'] and prediction['message'] == expected_message
        if case['expected'] == 'adjustment':
            passed = passed and prediction['adjustment_direction'] == case['expected_direction']
        row = dict(id=case['id'], kind=case['kind'], prediction=prediction, passed=passed)
        write(case['id']+'-ACTUAL.json', row)
        rows.append(row)
        print(json.dumps(row), flush=True)
        if not passed:
            write('STOP.json', dict(failed_case=case['id'], no_retuning_or_retry=True))
            raise RuntimeError('Frozen behavioral check failed')
    for path, expected in json.loads((root/'PROTECTED.json').read_text()).items():
        if sha(repo/path) != expected:
            raise RuntimeError('Protected evidence changed')
    write('SUMMARY.json', dict(real_affirmations_passed=1, real_affirmations_required=1,
                              synthetic_direction_controls_passed=2,
                              synthetic_direction_controls_required=2,
                              real_adjustment_accuracy='UNMEASURED', new_model_calls=0,
                              training_updates=0, protected_files_unchanged=True,
                              status='PARTIAL_SELECTED_PATTERN_BASELINE_PASS'))


if __name__ == '__main__':
    main()
