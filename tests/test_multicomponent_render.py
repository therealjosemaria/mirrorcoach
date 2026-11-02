import pytest

from scripts.render_multicomponent_review import narration_schedule,display_window


def test_review_audio_starts_after_source_and_never_overlaps():
    cues=[{'text':'Good range.'},{'text':'Keep your base steady.'}]
    schedule,end=narration_schedule(cues,[2.,3.],6.)
    assert schedule[0]['seconds']==6.5
    assert schedule[1]['seconds']>schedule[0]['seconds']+2.
    assert end>schedule[-1]['seconds']+3.


def test_review_rejects_missing_and_invalid_audio():
    for durations in ([],[0.],[float('nan')]):
        with pytest.raises(ValueError):narration_schedule([{'text':'Cue'}],durations,6.)


def test_short_display_excerpt_preserves_all_source_evidence_frames():
    plan={'times':[.5,1.875,3.1875]}
    assert display_window(384,16,.25,3.5,plan)==(4,56)
    assert display_window(384,16,0.,None)==(0,384)
    for start,end in [(1.,3.5),(.25,3.1875),(-1.,3.5),(0.,25.)]:
        with pytest.raises(ValueError):display_window(384,16,start,end,plan)
    with pytest.raises(ValueError):display_window(384,16,.25,3.5)
