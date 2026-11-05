import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('three_replay',Path(__file__).with_name('replay.py'))
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_source_and_frozen_scope():
    card=mod.check_inputs()
    assert card['voice']=='Reed (English (US))'
    assert card['caps']['new_pose_calls']==card['caps']['training_updates']==0
    assert card['source_sha256']==mod.sha(mod.PRIVATE/'healthfx-original.mp4')


def test_actual_schedule_and_no_hidden_band_relabel():
    path=mod.HERE/'DECISIONS.json'
    if not path.exists():pytest.skip('Actual speech prepare not yet run')
    plan=mod.load(path)
    assert {r['component'] for r in plan['scheduled']}=={'stance','hips','torso'}
    assert len(plan['scheduled'])==4 and not plan['discarded']
    assert all(b['start']>=a['end']+2-1e-8 for a,b in zip(plan['scheduled'],plan['scheduled'][1:]))
    assert all(r['start']>=r['evidence_time'] for r in plan['scheduled'])
    old=mod.load(mod.OLD/'PER_REP.json')['reps']
    assert len(plan['hip_start_observations'])==2
    for before,after in zip(old,plan['raw_per_rep']):
        for name in ('stance','torso'):assert before['components'][name]==after['components'][name]


def test_whole_video_encoded_and_audio_present():
    path=mod.HERE/'MEDIA.json'
    if not path.exists():pytest.skip('Media render not yet run')
    media=mod.load(path)
    assert abs(media['frames']/media['fps']-media['source_duration'])<.1
    assert {r['codec_type'] for r in media['probe']['streams']}=={'video','audio'}
    assert mod.sha(media['output'])==media['sha256']
