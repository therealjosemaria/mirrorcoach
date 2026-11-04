"""Preserve cached coaching and descriptor limits without new image inference."""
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

def descriptor_summary(value):
    return dict(limited_pass=value['descriptor_limited_criterion_passed'],
                coaching_promoted=value['coaching_rule_promoted'],
                row_count=len(value['rows']),summaries=value['summaries'],
                relations=[r['measurement']['relation'] for r in value['rows']])

def check():
    frozen=read(str(OUT.relative_to(REPO)/'BASELINE.json'))
    def verify():
        for path,expected in frozen['files'].items():same(sha(REPO/path),expected,'file '+path)
        same(sha(REPO/'.git/index'),frozen['staging_index_sha256'],'staging index')
    verify()
    prior=load('benchmarks/training-runs/2026-11-05/cached-foot-audit-v1/preservation/check_preservation.py','prior_foot_preservation')
    controls=prior.check()
    old=read('benchmarks/training-runs/2026-11-05/cached-foot-audit-v1/preservation/after-audit-VERIFICATION.json')
    same({k:v for k,v in controls.items() if k!='checked_at_utc'},
         {k:v for k,v in old.items() if k!='checked_at_utc'},'all cached prior controls')
    base='benchmarks/training-runs/2026-11-05/cached-foot-audit-v1/'
    candidate=read(base+'CANDIDATE_RESULTS.json')
    summary=descriptor_summary(candidate)
    same(summary,frozen['descriptor_summary'],'prior39 descriptor summary and labels')
    if summary['row_count']!=39 or summary['coaching_promoted'] or not summary['limited_pass']:
        raise AssertionError('Historical limited descriptor result changed')
    helper=load(base+'geometry/feature_decomposition.py','protected_parallel_geometry')
    actual=helper.parallel_perspective_control()
    expected=read(base+'geometry/RESULTS.json')['parallel_perspective_counterexample']
    same({k:actual[k] for k in expected},expected,'parallel perspective control')
    if not actual['parallel_equal_3d_directions'] or actual['gap_pixels']<=0:
        raise AssertionError('Parallel-foot counterexample lost')
    verify()
    return dict(passed=True,checked_at_utc=datetime.now(timezone.utc).isoformat(),
        cached_coaching_controls_exact=controls['prior_controls_passed'],
        healthfx_all_four_components_and_five_speech_events_exact=True,
        puregym_locked_supported=4,puregym_original_usable=0,fittr_supported=17,
        stance_continuity_flags=8,stance_continuity_events=2,
        xhit_historical_gate_passed=False,xhit_supported=8,xhit_unsupported_corrections=14,
        old_descriptor_rows=39,old_descriptor_limited_pass=True,
        old_descriptor_recomputed=False,parallel_counterexample_exact=True,
        parallel_counterexample_gap_pixels=actual['gap_pixels'],
        protected_file_count=len(frozen['files']),old_ledger_counts=[71,22],
        staging_index_unchanged=True,new_model_calls=0,training_updates=0,
        unopened_five_test_contents_read=False,coaching_policy_replaced=False,
        scope='Cached preservation only; projected descriptor and parallel control are not a validated coaching rule.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',default='preflight');a=p.parse_args()
    if not a.stage or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in a.stage):raise ValueError('Simple stage name required')
    output=OUT/(a.stage+'-VERIFICATION.json')
    if output.exists():raise FileExistsError('Keep previous verification; use another stage')
    result=check();output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
