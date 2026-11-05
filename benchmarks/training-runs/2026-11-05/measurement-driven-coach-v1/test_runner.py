from copy import deepcopy
import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('measurement_runner',Path(__file__).with_name('run.py'))
run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)


def test_source_generation_reproduces_saved_events_and_clock_translates():
    rows=list(run.observations())
    first,_=run.generate(rows)
    shifted=deepcopy(rows)
    for r in shifted:r['timestamp']+=200
    second,_=run.generate(shifted)
    assert len(first)==len(second)==5
    for a,b in zip(first,second):
        assert b['evidence_time']==pytest.approx(a['evidence_time']+200)
        assert b['message']==a['message']
    saved=run.load(run.HERE/'DECISIONS.json')['raw_events']
    assert [(r['message'],r['evidence_time']) for r in saved]==[(r['message'],r['evidence_time']) for r in first]


def test_old_outputs_are_not_used_to_select_new_events():
    samples=run.load(run.OLD/'MEASUREMENTS.json')['samples']
    changed=deepcopy(samples)
    for row in changed:
        for component in ('stance','hips','torso'):
            row[component].update(message='UNTRUSTED OLD OUTPUT',outcome='invented',match=False)
    original,_=run.generate(run.observations(samples))
    altered,_=run.generate(run.observations(changed))
    assert original==altered


def test_all_raw_nonmatches_and_no_spoken_duplicates_are_retained():
    saved=run.load(run.HERE/'DECISIONS.json')
    assert len(saved['scheduled'])==4 and len(saved['discarded'])==1
    assert saved['discarded'][0]['reason']=='duplicate'
    assert all(b['start']-a['end']>=2-1e-8 for a,b in zip(saved['scheduled'],saved['scheduled'][1:]))
    torso=[r['raw']['torso'] for r in saved['trace'] if 'torso' in r['raw']]
    assert sum(r.get('outcome')=='adjustment' for r in torso)==3


def test_final_webm_has_embedded_audio_and_full_duration():
    path=run.HERE/'FINAL_MEDIA.json'
    if not path.exists():pytest.skip('Final media verification not yet written')
    media=run.load(path)
    assert media['strict_decode_stderr']=='' and media['strict_decode_returncode']==0
    assert media['audio_codec']=='vorbis' and media['sample_rate']==48000
    assert media['output_sha256']==run.sha(media['output'])
    assert abs(media['output_duration_seconds']-media['source_duration_seconds'])<.15
    assert media['standalone_audio_uploads']==0
