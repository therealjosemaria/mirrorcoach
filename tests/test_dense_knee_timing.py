import pytest
from scripts.run_dense_knee_timing import band_intervals


def card():
    return dict(reference_high_angle=170.,reference_low_angle=70.,standing_progress_threshold=.1,low_progress_threshold=.9,maximum_crossing_bracket_width_seconds=.101)


def rows(angles):
    return [dict(source_pts_seconds=i/10,projected_internal_angle_degrees=a,minimum_visibility=.9) for i,a in enumerate(angles)]


def test_crossings_report_intervals_and_no_accuracy_claim():
    r=band_intervals(rows([170,150,75,70,90,165,170]),card())
    assert r['events']['leave_upper']['time_interval_seconds']==[0.,.1]
    assert r['descent_between_bands_seconds']==pytest.approx([0.,.2])
    assert r['ascent_between_bands_seconds']==pytest.approx([0.,.2])
    assert r['independent_timing_accuracy_measured'] is False


def test_chatter_missing_pose_and_wide_brackets_fail_closed():
    with pytest.raises(ValueError):band_intervals(rows([170,150,75,90,75,90,170]),card())
    a=rows([170,150,75,70,90,165,170]);a[2]['projected_internal_angle_degrees']=None
    with pytest.raises(ValueError,match='Unusable'):band_intervals(a,card())
    a=rows([170,150,75,70,90,165,170]);a[1]['source_pts_seconds']=.11
    with pytest.raises(ValueError,match='wide'):band_intervals(a,card())
