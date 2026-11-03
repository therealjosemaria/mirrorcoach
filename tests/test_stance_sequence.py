import pytest
from mirrorcoach.stance_cue_gate import StanceCueGate
from scripts.prepare_stance_sequence import choose_samples
from scripts.run_stance_sequence import audit_frame


def test_gate_waits_for_evidence_and_never_repeats_after_match_or_occlusion():
    g=StanceCueGate()
    assert g.update(0,'narrower') is None
    assert g.update(.1,'narrower') is None
    assert g.update(.2,'narrower') is not None
    assert g.update(.3,'matches') is None
    assert g.update(.4,'unobservable') is None
    assert all(g.update(.5+i*.1,'narrower') is None for i in range(5))


def test_gate_resets_on_unknown_or_gap_and_rejects_noncausal_order():
    g=StanceCueGate()
    for t,r in [(0,'narrower'),(.1,'unobservable'),(.2,'narrower'),(.5,'narrower'),(.6,'narrower')]:assert g.update(t,r) is None
    assert g.update(.7,'narrower') is not None
    with pytest.raises(ValueError):g.update(.7,'matches')


def test_native_sampling_preserves_time_and_caps():
    rows=choose_samples([i/30 for i in range(900)],11.512,19.486)
    assert len(rows)==80 and len({r['index'] for r in rows})==80
    assert all(abs(r['source_pts_seconds']-r['target_seconds'])<=1/60 for r in rows)
    with pytest.raises(ValueError):choose_samples([i/30 for i in range(900)],0,9)
    with pytest.raises(ValueError):choose_samples([0,.1,.1],0,.1)


def test_suppression_cannot_hide_bad_settled_perception():
    windows=dict(clearly_narrow=[0,1],settled=[2,3])
    row=dict(source_pts_seconds=2.5,prediction={'relationship':'narrower'},emitted_cue=None)
    assert audit_frame(row,windows)=='Wrong raw relation in settled'
    row['prediction']['relationship']='matches'
    assert audit_frame(row,windows) is None
    row['emitted_cue']='instruction'
    assert audit_frame(row,windows)=='Instruction outside clearly narrow interval'
