"""Root-executed single-fit runner. --self-test performs no fit or inference."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from mirrorcoach.reference_posture import ReferencePostureModel, _family_quantile
from features import FEATURE_NAMES


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked(path, expected):
    if sha(path) != expected:
        raise ValueError('Frozen hash mismatch: ' + str(path))


def reserve(path, payload):
    """O_EXCL creation is the atomic, durable consumed-attempt counter."""
    import os
    with Path(path).open('x') as stream:
        json.dump(payload, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())


def validate_rows(rows, lock):
    """No fit: validate the entire future fit and calibration before reservation."""
    model = ReferencePostureModel(FEATURE_NAMES,
        minimum_fit_families=lock['minimum_fit_families'],
        minimum_calibration_families=lock['minimum_calibration_families'])
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate packet identities')
    if any(r.get('fit_role') not in ('fit', 'calibration') for r in rows):
        raise ValueError('Only reference fit/calibration rows allowed')
    usable = [r for r in rows if r.get('usable')]
    for row in usable:
        model._validate(row, True)
    fit = [r for r in usable if r['fit_role'] == 'fit']
    cal = [r for r in usable if r['fit_role'] == 'calibration']
    for role, group, minimum in [('fit', fit, lock['minimum_fit_families']),
                                  ('calibration', cal, lock['minimum_calibration_families'])]:
        if len({r['family'] for r in group}) < minimum:
            raise ValueError('Insufficient usable ' + role + ' families')
    if ({r['family'] for r in fit} & {r['family'] for r in cal}
            or {r['source_id'] for r in fit} & {r['source_id'] for r in cal}):
        raise ValueError('Fit/calibration family or source leakage')
    if not any(_family_quantile(fit, i, .75)-_family_quantile(fit, i, .25)>1e-12
               for i in range(len(FEATURE_NAMES))):
        raise ValueError('No varying retrieval features')
    for context, position in {(r['context'], r['position']) for r in cal}:
        if len({r['family'] for r in fit if r['context']==context and r['position']==position})<3:
            raise ValueError('Fewer than three fit families for calibration context/class')
    if not any(r['position']=='bottom' for r in cal):
        raise ValueError('Bottom examples required for posture calibration')
    return model, fit, cal


def run(args):
    lock = json.loads((HERE/'EXECUTION_LOCK.json').read_text())
    deadline = dt.datetime.fromisoformat(lock['started_at_utc']) + dt.timedelta(minutes=lock['A_wall_minutes'])
    if dt.datetime.now(dt.timezone.utc)>deadline:
        raise ValueError('Original Stage A wall deadline exceeded')
    if lock['reference_fits_max'] != 1 or lock['calibration_passes_max'] != 1:
        raise ValueError('Single fit/calibration frozen limits changed')
    code = {str(REPO/'mirrorcoach/reference_posture.py'): args.model_sha256,
            str(HERE/'features.py'): args.extractor_sha256,
            str(Path(__file__).resolve()): args.runner_sha256}
    checked(args.features, args.features_sha256)
    for path, digest in code.items(): checked(path, digest)
    for path, digest in json.loads((HERE/'PROTECTED.json').read_text()).items():
        checked(REPO/path, digest)
    configuration = json.loads((HERE/'POSE_CONFIGURATION_LOCK.json').read_text())
    contract = json.loads((REPO/'benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json').read_text())
    if any(contract.get(k)!=v for k,v in configuration.items()):
        raise ValueError('Frozen pose configuration changed')
    features = json.loads(Path(args.features).read_text())
    checked(features['packet'], features['packet_sha256'])
    checked(features['raw_ledger_path'], features['raw_ledger_sha256'])
    packet = json.loads(Path(features['packet']).read_text())
    images = {r['id']:r for r in packet['rows']}
    if set(images) != {r['id'] for r in features['rows']}:
        raise ValueError('Feature/packet identity mismatch')
    from infer_packet import validate_roles
    validate_roles(packet['rows'], json.loads((REPO/'benchmarks/training-runs/2026-11-03/family-split-v4.json').read_text()))
    for row in features['rows']:
        original = images[row['id']]
        if any(row.get(k)!=original.get(k) for k in ('source_id','family','source_role','fit_role','position','context','facing')):
            raise ValueError('Feature/packet metadata mismatch')
        checked(original['image_path'], original['image_sha256'])
    model, fit, cal = validate_rows(features['rows'], lock)
    private = REPO/'benchmarks/private/reference-posture-run-v1/candidate'
    output = private/'model.json'
    if output.exists() or (HERE/'FIT_RESULT.json').exists():
        raise FileExistsError('Candidate/result already exists')
    private.mkdir(parents=True, exist_ok=True)
    metadata = dict(timestamp=dt.datetime.now(dt.timezone.utc).isoformat(),
                    features_sha256=args.features_sha256, code_sha256=code,
                    execution_lock_sha256=sha(HERE/'EXECUTION_LOCK.json'),
                    protected_manifest_sha256=sha(HERE/'PROTECTED.json'),
                    configuration_sha256=sha(HERE/'POSE_CONFIGURATION_LOCK.json'))
    # Never retry a consumed fit/calibration after an exception or interruption.
    if (private/'calibration-reservation.json').exists():
        raise FileExistsError('Calibration already reserved')
    reserve(private/'fit-reservation.json', dict(metadata, attempts=1))
    model.fit(fit)
    reserve(private/'calibration-reservation.json', dict(metadata, attempts=1))
    model.calibrate(cal)
    digest = model.save(output)
    result = dict(metadata, model_path=str(output), model_sha256=digest,
                  fit_rows=len(fit), calibration_rows=len(cal),
                  fit_families=len({r['family'] for r in fit}),
                  calibration_families=len({r['family'] for r in cal}),
                  position_counts={role:{position:dict(rows=sum(r['position']==position for r in group),families=len({r['family'] for r in group if r['position']==position})) for position in ('standing','bottom','neutral')} for role,group in [('fit',fit),('calibration',cal)]},
                  source_admitted_rows=len(features['rows']),
                  unusable_rows=[dict(id=r['id'],reason=r.get('reason')) for r in features['rows'] if not r.get('usable')],
                  scaling=model.scaling, calibration=model.calibration,
                  reference_fits=1, calibration_passes=1)
    reserve(HERE/'FIT_RESULT.json', result)
    return result


def self_test():
    """Synthetic validation/reservation checks only; never calls fit/calibrate."""
    import tempfile
    rows=[]
    for role, n in [('fit',8),('calibration',4)]:
        for family in range(n):
            for position in ('standing','bottom','neutral'):
                rows.append(dict(id=f'{role}-{family}-{position}',source_id=f'{role}-{family}',
                    family=f'{role}-{family}',source_role='training_pool',fit_role=role,
                    usable=True,context='test',position=position,features=[family,1,2,3],torso_degrees=20))
    lock=dict(minimum_fit_families=8,minimum_calibration_families=4)
    model,fit,cal=validate_rows(rows,lock)
    assert model.rows is None and model.calibration is None
    def rejects(values):
        try: validate_rows(values,lock)
        except ValueError: return
        raise AssertionError('Expected rejection')
    rejects([r for r in rows if r['family']!='fit-7'])
    rejects([dict(r,features=[float('nan'),1,2,3]) if r['id']=='calibration-0-bottom' else r for r in rows])
    rejects([dict(r,family='fit-0') if r['family']=='calibration-0' else r for r in rows])
    rejects(rows+[rows[0]])
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'reservation'
        reserve(path,dict(attempts=1))
        try:reserve(path,dict(attempts=2))
        except FileExistsError:pass
        else:raise AssertionError('Reservation overwrite')
        assert json.loads(path.read_text())['attempts']==1
    print('PASS: synthetic validation and atomic reservation; zero fits/calibrations/inference')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    for name in ('features','features-sha256','model-sha256','extractor-sha256','runner-sha256'):
        parser.add_argument('--'+name)
    args=parser.parse_args()
    if args.self_test:self_test()
    else:
        if any(getattr(args,n.replace('-','_')) is None for n in ('features','features-sha256','model-sha256','extractor-sha256','runner-sha256')):
            parser.error('All frozen input/code hashes required')
        print(json.dumps(run(args),indent=2))
