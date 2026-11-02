import pytest

from scripts.render_guidance_prototype import audio_duration,schedule_cues


def row(t,text='Keep this range',end=None):
    return {'generated_at':t,'measurement':{'standing_reached':t if end is None else end},
            'guidance':{'candidate_text':text,'status':'reference_range_reinforcement'}}


def test_replay_speech_suppresses_repeats_stale_evidence_and_overlapping_cues():
    result=schedule_cues([row(2),row(4,'New cue'),row(9),row(12,'Different cue'),row(20,end=10),row(33)])
    assert [r['seconds'] for r in result]==[2,12,33]
    assert schedule_cues([row(2,end=3)])==[]


def test_empty_speech_export_cannot_be_presented_as_a_spoken_prototype():
    assert audio_duration(b'3.25\n')==3.25
    for value in (b'N/A\n',b'0',b'nan',b'inf'):
        with pytest.raises(RuntimeError):audio_duration(value)
