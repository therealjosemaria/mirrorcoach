"""Verify the pinned existing runtime without permitting image inference."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import platform
import sys
import time

ROOT=Path(__file__).resolve().parents[5]
CONTRACT=ROOT/'benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify_assets(mp,contract):
    if mp.__version__!=contract['mediapipe']:
        raise ValueError('Pinned MediaPipe version mismatch; no install or inference')
    actual={}
    for relative,expected in contract['model_assets'].items():
        path=Path(mp.__file__).parent/relative
        if not path.is_file() or sha(path)!=expected:
            raise ValueError('Pinned model asset missing or changed; no download')
        actual[relative]=expected
    return actual

def main():
    import mediapipe as mp
    contract=json.loads(CONTRACT.read_text())
    assets=verify_assets(mp,contract)
    calls=0
    original=mp.solutions.pose.Pose.process
    def forbidden_process(*args,**kwargs):
        nonlocal calls
        calls+=1
        raise AssertionError('No image processing allowed during constructor preflight')
    mp.solutions.pose.Pose.process=forbidden_process
    start=time.perf_counter()
    try:
        with mp.solutions.pose.Pose(**contract['configuration']):
            pass
    finally:
        mp.solutions.pose.Pose.process=original
    assert calls==0
    result=dict(passed=True,at_utc=datetime.now(timezone.utc).isoformat(),
        executable=sys.executable,python=platform.python_version(),mediapipe=mp.__version__,
        configuration=contract['configuration'],model_assets=assets,
        constructor_seconds=time.perf_counter()-start,new_image_calls=calls,
        training_updates=0,images_loaded=0,contract_sha256=sha(CONTRACT),
        script_sha256=sha(__file__),execution_scope='Constructor only; no image, crop, pose output or quality claim.')
    Path(__file__).with_name('RUNTIME_PREFLIGHT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
