import pytest
from mirrorcoach.tempo_feedback import compare_tempo,conservative_reference_band,warp_phase_time


def compare(d,a,**kw):
    args=dict(eligible=True,match_reference_goal=True,completed_rep=True,measurement_kind='full_phase',target_kind='full_phase');args.update(kw)
    return compare_tempo(d,a,{'descent':[.88,1.32],'ascent':[.88,1.32]},**args)


def test_precise_phase_and_direction_with_descent_priority():
    assert compare([.5,.6],[1.,1.2])['cue']=='Lower a little more slowly.'
    assert compare([1.6,1.8],[1.,1.2])['cue']=='Lower a little quicker.'
    assert compare([1.,1.2],[.5,.6])['cue']=='Stand up a little more slowly.'
    assert compare([1.,1.2],[1.6,1.8])['cue']=='Stand up a little quicker.'
    assert compare([.5,.6],[.5,.6])['phase']=='descent'


def test_overlap_context_censoring_and_semantic_mismatch_withhold():
    assert compare([.8,1.],[1.,1.2])['cue'] is None
    for kw in [dict(eligible=False),dict(completed_rep=False),dict(match_reference_goal=False),dict(target_kind='reference_band')]:
        assert compare([.5,.6],[1.,1.2],**kw)['cue'] is None
    assert compare(None,[.5,.6])['cue'] is None


def test_reference_uncertainty_is_not_collapsed():
    assert conservative_reference_band([.8,1.])==pytest.approx([.64,1.2])
    with pytest.raises(ValueError):conservative_reference_band([0.,1.])


def test_piecewise_clock_is_continuous_and_keeps_unchanged_phase_duration():
    assert warp_phase_time(0.,.1,1.2,.5)==0.
    assert warp_phase_time(1.2,.1,1.2,.5)==pytest.approx(.65)
    assert warp_phase_time(2.4,.1,1.2,.5)-warp_phase_time(1.3,.1,1.2,.5)==pytest.approx(1.1)
    with pytest.raises(ValueError):warp_phase_time(1.,.1,1.2,0.)
