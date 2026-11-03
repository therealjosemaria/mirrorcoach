import pytest
from scripts.summarize_knee_sequence import summarize_samples


def rows(angles):
    return [dict(source_pts_seconds=t, projected_internal_angle_degrees=a, minimum_visibility=.9)
            for t,a in zip([1.,1.5,2.5,3.],angles)]


def test_sparse_ordering_and_timing_do_not_invent_events():
    result=summarize_samples(rows([165.,85.,75.,160.]))
    assert result['sampled_bend_unbend_pattern_supported']
    assert result['sampling_gaps_seconds']==[.5,1.,.5]
    assert result['observation_span_seconds']==2.
    assert all(result[k] is None for k in ('descent_duration_seconds','ascent_duration_seconds','bottom_dwell_seconds'))
    assert result['precise_tempo_measured'] is False
    assert summarize_samples(rows([70.,160.,165.,75.]))['sampled_bend_unbend_pattern_supported'] is False


def test_missing_low_visibility_or_wrong_times_rejected():
    data=rows([165.,85.,None,160.])
    with pytest.raises(ValueError,match='finite measured'):summarize_samples(data)
    data=rows([165.,85.,75.,160.]);data[1]['minimum_visibility']=.59
    with pytest.raises(ValueError,match='visibility'):summarize_samples(data)
    data=rows([165.,85.,75.,160.]);data[1]['source_pts_seconds']=1.
    with pytest.raises(ValueError,match='increasing'):summarize_samples(data)
