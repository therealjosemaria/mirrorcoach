import pytest

from mirrorcoach.reference import KEYS
from mirrorcoach.tempo import CausalTempoTracker


def fixture():
    values=[170,170,150,120,90,70,70,90,120,150,170,170]
    rows=[{'seconds':i*.1,**{key:float(v) for key in KEYS}} for i,v in enumerate(values)]
    ref={'times':[i*.1 for i in range(1,11)],'top':[170]*4,'scales':[100]*4,
         'poses':[tuple((170-values[i])/100 for _ in range(4)) for i in range(1,11)],
         'boundaries':{'descent_start':.1,'bottom_reached':.5,'ascent_start':.6,'standing_reached':1.}}
    phases=['standing','descent','descent','descent','descent','bottom_hold','ascent','ascent','ascent','ascent','standing','standing']
    return rows,ref,phases


def run(rows,ref,phases):
    tracker=CausalTempoTracker(ref);emitted=[]
    for row,phase in zip(rows,phases):
        result=tracker.update(row,{'seconds':row['seconds'],'phase':phase})
        if result:emitted.append(result)
    return emitted,tracker


def test_completed_refinement_uses_only_frames_seen_at_emission():
    rows,ref,phases=fixture();results,_=run(rows,ref,phases)
    result=results[0]
    assert result['generated_at']==pytest.approx(1.)
    assert result['source_frame_time_max']<=result['generated_at']
    assert result['refined_durations_seconds']['bottom_hold']==pytest.approx(.1)
    for end in range(1,len(rows)):
        prefix,_=run(rows[:end],ref,phases[:end])
        assert prefix==[r for r in results if r['generated_at']<=rows[end-1]['seconds']]


def test_refinement_preserves_slow_query_clock():
    rows,ref,phases=fixture();original,_=run(rows,ref,phases)
    slowed=[{**r,'seconds':r['seconds']*2} for r in rows];results,_=run(slowed,ref,phases)
    for key,value in original[0]['refined_durations_seconds'].items():
        assert results[0]['refined_durations_seconds'][key]==pytest.approx(2*value)


def test_gap_and_stream_cutoff_cannot_produce_complete_rep():
    rows,ref,phases=fixture();results,tracker=run(rows[:9],ref,phases[:9])
    assert not results
    partial=tracker.finish();assert partial['refined_boundaries'] is None
    assert partial['causal_detected_boundaries']['standing_reached'] is None
    rows[5]['seconds']=2.
    results,_=run(rows[:6],ref,phases[:6]);assert not results[0]['fully_bounded_cycle']


def test_continued_descent_retracts_provisional_bottom_not_original_onset():
    rows,ref,phases=fixture();phases[4]='bottom_hold';phases[5]='descent';phases[6]='bottom_hold';phases[7]='ascent'
    results,_=run(rows,ref,phases)
    assert results[0]['causal_detected_boundaries']['descent_start']==pytest.approx(.1)
    assert results[0]['causal_detected_boundaries']['bottom_reached']==pytest.approx(.6)


def test_phase_feature_clock_mismatch_rejected():
    rows,ref,_=fixture();tracker=CausalTempoTracker(ref)
    with pytest.raises(ValueError):tracker.update(rows[0],{'seconds':1.,'phase':'standing'})


def test_alignment_cannot_label_an_earlier_cycle_as_current_return():
    rows,ref,phases=fixture()
    merged=[{**row,'seconds':i*.1} for i,row in enumerate(rows*2)]
    bad_phases=phases[:10]+['ascent']*(len(merged)-11)+['standing']
    results,_=run(merged,ref,bad_phases)
    result=results[-1]
    assert result['status']=='return_alignment_censored'
    assert result['fully_bounded_cycle'] is False
    assert result['refined_boundaries'] is None and result['refined_durations_seconds'] is None
    assert result['generated_at']-result['rejected_refined_boundaries']['standing_reached']>.75


def test_long_hold_is_preserved_in_post_rep_refinement():
    rows,ref,phases=fixture()
    held=rows[:6]+[dict(rows[5]) for _ in range(20)]+rows[6:]
    held=[{**r,'seconds':i*.1} for i,r in enumerate(held)]
    labels=phases[:6]+['bottom_hold']*20+phases[6:]
    results,_=run(held,ref,labels)
    assert results[0]['refined_durations_seconds']['bottom_hold']==pytest.approx(2.1)
