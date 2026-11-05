import importlib.util
import math
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('reference_renderer',Path(__file__).parents[1]/'scripts/render_reference_posture.py')
render=importlib.util.module_from_spec(spec);spec.loader.exec_module(render)


def test_clock_selects_only_latest_past_and_expires_missing_evidence():
    rows=[dict(timestamp=1),dict(timestamp=1.2),dict(timestamp=2)]
    assert render.latest_past(rows,.9) is None
    assert render.latest_past(rows,1.19)==rows[0]
    assert render.latest_past(rows,1.2)==rows[1]
    assert render.latest_past(rows,1.45)==rows[1]
    assert render.latest_past(rows,1.46) is None
    with pytest.raises(ValueError):render.validate_trace([dict(timestamp=1),dict(timestamp=1)])


def test_cue_text_only_visible_during_actual_half_open_speech_interval():
    events=[dict(start=1.,end=2.,message='One'),dict(start=4.,end=5.,message='Two')]
    render.validate_schedule(events,8)
    assert render.active_cue(events,.99) is None
    assert render.active_cue(events,1.)['message']=='One'
    assert render.active_cue(events,2.) is None
    assert render.active_cue(events,3.9) is None
    assert render.active_cue(events,4.)['message']=='Two'


@pytest.mark.parametrize('events',[
    [dict(start=0,end=2,message='One'),dict(start=1,end=3,message='Two')],
    [dict(start=0,end=2,message='One'),dict(start=3,end=4,message='Two')],
    [dict(start=0,end=2,message='One',evidence_time=1)],
    [dict(start=-1,end=1,message='One')],
    [dict(start=0,end=float('nan'),message='One')],
    [dict(start=9,end=10.01,message='One')],
])
def test_invalid_or_overlapping_schedule_rejected(events):
    with pytest.raises(ValueError):render.validate_schedule(events,10)


def test_inverse_crop_resize_letterbox_and_native_display_mapping():
    transform=dict(native_size_wh=[640,360],crop_xywh_native=[100,20,400,300],
                   scale_xy=[.5,.5],pad_left_top=[10,0])
    # Native(300,120) -> crop(200,100) -> resize(100,50)+padding(10,0).
    native=render.native_point([110/220,50/150],[220,150],transform)
    assert native==pytest.approx((300,120))
    assert render.display_point(native,[640,360])==pytest.approx((300,190))
    assert render.display_point((180,320),[360,640])==pytest.approx((320,250))


def test_padding_outside_native_frame_does_not_draw_a_joint():
    transform=dict(native_size_wh=[100,100],crop_xywh_native=[0,0,100,100],
                   scale_xy=[1,1],pad_left_top=[20,0])
    assert render.native_point([0,.5],[120,100],transform) is None
    assert render.native_point([float('nan'),.5],[120,100]) is None


def test_fitted_rays_follow_facing_and_do_not_use_fixed_old_angle():
    left=render.reference_ray((100,100),50,40,'image_left')
    right=render.reference_ray((100,100),50,40,'image_right')
    assert left[0]==pytest.approx(100-50*math.sin(math.radians(40)))
    assert right[0]-100==pytest.approx(100-left[0])
    assert right[1]==pytest.approx(left[1])
    assert render.reference_ray((100,100),50,10,'image_left')!=left


def test_dynamic_disjoint_bands_and_signed_nearest_region_deviation():
    first=render.band_details(dict(measured_degrees=35,accepted_intervals=[[10,20],[40,50]]))
    assert first['nearest']==40 and first['delta']==-5
    second=render.band_details(dict(measured_degrees=35,accepted_intervals=[[25,30]]))
    assert second['nearest']==30 and second['delta']==5
    assert render.band_details(dict(measured_degrees=28,accepted_intervals=[[25,30]]))['delta']==0
    assert render.band_details(dict(measured_degrees=28))['delta'] is None


def test_direct_and_nested_model_outputs_and_rejection_are_not_fabricated():
    p=dict(measured_degrees=42,accepted_intervals=[[30,35]],reason='guide_toward_compatible_region')
    assert render.posture_prediction(dict(prediction=p))==p
    assert render.posture_prediction(dict(prediction=dict(position={},posture=p)))==p
    assert render.posture_prediction(dict(prediction=dict(position=dict(reason='rejected'),posture=None)))=={}


def test_malformed_fitted_band_cannot_silently_use_a_default():
    with pytest.raises(ValueError):render.band_details(dict(measured_degrees=25,accepted_intervals=[[40,20]]))


def test_component_titles_keep_stance_separate_from_torso_matching():
    assert render.component_title({'component_scope':'stance'})=='STANCE WIDTH | preserved reference'
    assert render.component_title({'component_scope':'torso'})=='TORSO | fitted reference matching'
    assert render.component_title(None)=='TORSO | fitted reference matching'


def test_queued_cue_displays_earlier_evidence_not_current_frame_time():
    cue=dict(start=69.33,evidence_time=67.6,evidence=dict(prediction=dict(measured_degrees=21.14)))
    label=render.cue_evidence_label(cue)
    assert '67.60s' in label and '21.14 deg' in label and '69.33' not in label
    assert 'width/reference 0.570' in render.cue_evidence_label(dict(start=49.4,evidence=dict(relative_ratio=.57)))
