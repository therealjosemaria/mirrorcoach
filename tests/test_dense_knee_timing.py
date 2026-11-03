import pytest
from scripts.run_dense_knee_timing import band_intervals,calibrated_bands,planned_frame_indices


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


def test_shared_calibration_and_insufficient_range():
    c=calibrated_bands(rows([170,150,75,70,90,165,170]))
    assert c['reference_high_angle']==170 and c['reference_low_angle']==70
    assert c['standing_progress_threshold']==.1 and c['low_progress_threshold']==.9
    with pytest.raises(ValueError,match='range'):calibrated_bands(rows([170]*7))


def test_staged_frame_cap_keeps_legacy_and_reference_limits():
    assert planned_frame_indices('first',45,[])==[0]
    assert list(planned_frame_indices('rest',31,[{'usable':True}]))==list(range(1,31))
    assert list(planned_frame_indices('rest',45,[{'usable':True}]))[-1]==44
    with pytest.raises(ValueError):planned_frame_indices('first',46,[])
    with pytest.raises(ValueError):planned_frame_indices('rest',45,[{'usable':False}])
