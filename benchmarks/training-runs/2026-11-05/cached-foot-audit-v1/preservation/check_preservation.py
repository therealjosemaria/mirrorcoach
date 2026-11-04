"""Reuse exact cached controls and failed XHIT score; no model or image access."""
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import importlib.util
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

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,REPO/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def ledger_summary(path):
    rows=[json.loads(line) for line in (REPO/path).read_text().splitlines()]
    return dict(record_types=dict(Counter(r['type'] for r in rows)),
                pose_source_counts=dict(Counter(r['source_id'] for r in rows if r['type']=='pose')))

def check():
    frozen=read(str(OUT.relative_to(REPO)/'BASELINE.json'))
    def verify():
        for path,expected in frozen['files'].items():same(sha(REPO/path),expected,'file '+path)
        same(sha(REPO/'.git/index'),frozen['staging_index_sha256'],'staging index')
        for path,expected in frozen['ledgers'].items():same(ledger_summary(path),expected,'ledger '+path)
    verify()
    old=load('benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/preservation/check_preservation.py','prior_cached_preservation')
    controls=old.check()
    previous=read('benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/preservation/after-xhit-stop-VERIFICATION.json')
    same({k:v for k,v in controls.items() if k!='checked_at_utc'},
         {k:v for k,v in previous.items() if k!='checked_at_utc'},'all prior passing controls')
    scorer=load('benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/score_source.py','prior_xhit_score')
    xhit=scorer.run(REPO/'benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/PLAN-xqvCmoLULNY.json',
                    REPO/'benchmarks/private/squat-six-transfer-v1/inference/xqvCmoLULNY-poses.jsonl')
    same(xhit,read('benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/SCORE-xqvCmoLULNY.json'),'entire failed XHIT score')
    supported=sum(r['supported'] for r in xhit['contexts']);unsupported=sum(r['unsupported'] for r in xhit['contexts'])
    same([xhit['passed'],supported,unsupported],[False,8,14],'XHIT frozen failed counts')
    verify()
    return dict(passed=True,checked_at_utc=datetime.now(timezone.utc).isoformat(),
        prior_controls_passed=controls['passed'],healthfx_all_four_components_and_five_speech_events_exact=True,
        puregym_locked_supported=4,puregym_original_usable=0,fittr_supported=17,
        stance_continuity_flags=8,stance_continuity_events=2,
        xhit_historical_gate_passed=False,xhit_supported=8,xhit_unsupported_corrections=14,
        protected_file_count=len(frozen['files']),ledgers=frozen['ledgers'],
        staging_index_unchanged=True,new_model_calls=0,training_updates=0,
        unopened_five_test_contents_read=False,production_coaching_replacement=False,
        scope='Exact cached retention only; does not rescue the failed XHIT score or validate a new descriptor.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',default='preflight');a=p.parse_args()
    if not a.stage or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in a.stage):raise ValueError('Simple stage name required')
    output=OUT/(a.stage+'-VERIFICATION.json')
    if output.exists():raise FileExistsError('Keep previous verification; use a different stage')
    result=check();output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
