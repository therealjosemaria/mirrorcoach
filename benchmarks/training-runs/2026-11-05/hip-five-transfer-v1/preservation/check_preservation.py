"""Hip-only cached checks; all deferred foot evidence is hash/output protected."""
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPO=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO))


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads((REPO/path).read_text())
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def same(actual,expected,label):
    if canonical(actual)!=canonical(expected):raise AssertionError('Preservation mismatch: '+label)

def ledger_counts(path):
    rows=[json.loads(x) for x in (REPO/path).read_text().splitlines()]
    return dict(types=dict(Counter(r['type'] for r in rows)),
                poses=dict(Counter(r['source_id'] for r in rows if r['type']=='pose')))

def check():
    frozen=read(str(OUT.relative_to(REPO)/'BASELINE.json'))
    def verify():
        for path,expected in frozen['files'].items():same(sha(REPO/path),expected,'file '+path)
        same(sha(REPO/'.git/index'),frozen['staging_index_sha256'],'staging index')
        for path,expected in frozen['ledgers'].items():same(ledger_counts(path),expected,'ledger '+path)
    verify()
    from mirrorcoach.locked_hip_leg import LockedHipLeg
    from mirrorcoach.hip_back_guidance import measure,describe
    from mirrorcoach.hip_practice import assess
    from scripts.run_visible_leg_lock import replay as hip_replay
    from scripts.run_stance_continuity import replay as stance_replay
    base=read('benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/preservation/HEALTHFX_BASELINE.json')
    raw=[read(p) for p in base['hip_input_paths']];rules=base['hip_measure_rules']
    locked=LockedHipLeg(raw[0]['points'],raw[0]['image_size'],rules)
    measured=[locked.measure(r['points'],r['image_size']) for r in raw]
    same(locked.side,'left','Healthfx default leg')
    same(measured,base['hip_measurements'],'Healthfx exact hip measurements')
    same(measured,[measure(r['points'],r['image_size'],rules) for r in raw],'Healthfx original measure')
    same(assess(*measured,exercise='bodyweight_squat',facing=base['hip_facing']),base['hip_feedback'],'Healthfx hip advice')
    same(describe(*measured,rules,facing=base['hip_facing']),base['historical_hip_back_describe'],'historical Healthfx teaching')
    puregym=hip_replay();same(puregym,read('benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/REPLAY.json'),'whole PureGym locked replay')
    stance=stance_replay();same(stance,read('benchmarks/training-runs/2026-11-05/stance-continuity-v1/REPLAY.json'),'whole stance continuity replay')
    historical=read('benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/EARLY_RESULTS.json')
    old_puregym=next(r for r in historical['cases'] if r['source_id']=='l83R5PblSMA')
    fittr=next(r for r in historical['cases'] if r['source_id']=='Ul2idJKmpAc')
    same([old_puregym['usable'],old_puregym['passed'],fittr['supported']],[0,False,17],'saved historical cases')
    xhit=read('benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/SCORE-xqvCmoLULNY.json')
    same([xhit['passed'],sum(r['supported'] for r in xhit['contexts']),sum(r['unsupported'] for r in xhit['contexts'])],[False,8,14],'saved failed XHIT counts')
    verify()
    return dict(passed=True,checked_at_utc=datetime.now(timezone.utc).isoformat(),healthfx_hip_exact=True,
        healthfx_default_leg='left',puregym_locked_supported=len(puregym['predictions']),
        puregym_original_usable=0,stance_flags=len(stance['flag_checks']),stance_events=len(stance['events']),
        all_old_healthfx_components_and_five_speech_records_hash_protected=True,
        saved_fittr_supported=17,saved_xhit_supported=8,saved_xhit_unsupported=14,
        old39_descriptor_and_parallel_counterexample_hash_protected=True,
        protected_file_count=len(frozen['files']),old_ledgers=frozen['ledgers'],
        staging_index_unchanged=True,new_model_calls=0,training_updates=0,
        foot_feature_calculations=0,foot_calibration_or_descriptor_reruns=0,
        new_five_source_contents_read_by_this_worker=False,
        scope='Hip/stance cached regression checks plus hash-only deferred foot history; no new-source accuracy claim.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',default='preflight');a=p.parse_args()
    if not a.stage or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in a.stage):raise ValueError('Simple stage name required')
    output=OUT/(a.stage+'-VERIFICATION.json')
    if output.exists():raise FileExistsError('Keep previous verification; use another stage')
    result=check();output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
