from copy import deepcopy
import math
import pytest

from rectified_yaw import recover_yaw
from synthetic_controls import scene


@pytest.mark.parametrize('camera',[0,30])
@pytest.mark.parametrize('yaw',[0,15,-15])
def test_six_known_scenes_recover_both_angles_without_false_outward(camera,yaw):
    context,frame,feet=scene(camera,yaw)
    for foot in feet:
        result=recover_yaw(**foot,context=context,frame_context=frame)
        assert result['status']=='measured'
        assert result['outward_yaw_degrees']==pytest.approx(yaw,abs=1e-8)
        assert result['relation']==('outward' if yaw>0 else 'inward' if yaw<0 else 'parallel_or_uncertain')


GUARDS=['missing_matrix','unvalidated_calibration','unknown_plane','unknown_body',
        'unknown_identity','context_mismatch','unknown_lens','unknown_uncertainty',
        'degenerate_axis','mapping_mismatch','nonfinite_matrix','excessive_uncertainty']


def guard_input(kind):
    context,frame,feet=scene(0,15);foot=deepcopy(feet[0])
    if kind=='missing_matrix':context.pop('image_to_metric_plane')
    elif kind=='unvalidated_calibration':context['evidence']['metric_rectification']['validated']=False
    elif kind=='unknown_plane':context['evidence']['endpoints_on_plane']['validated']=False
    elif kind=='unknown_body':context['evidence']['body_frame']['validated']=False
    elif kind=='unknown_identity':context['evidence']['foot_identity']['validated']=False
    elif kind=='context_mismatch':frame['context_id']='different_camera'
    elif kind=='unknown_lens':context['evidence']['lens_transform']['validated']=False
    elif kind=='unknown_uncertainty':context['evidence']['uncertainty']['validated']=False
    elif kind=='degenerate_axis':foot['foot_index_px']=foot['heel_px']
    elif kind=='mapping_mismatch':frame['image_mapping']['mirrored']=True
    elif kind=='nonfinite_matrix':context['image_to_metric_plane'][0][0]=math.nan
    elif kind=='excessive_uncertainty':context['metric_point_error_m']=1.
    return context,frame,foot


@pytest.mark.parametrize('kind',GUARDS)
def test_twelve_missing_or_inconsistent_conditions_reject(kind):
    context,frame,foot=guard_input(kind)
    result=recover_yaw(**foot,context=context,frame_context=frame)
    assert result['status']=='rejected' and 'outward_yaw_degrees' not in result


def test_one_nonzero_bound_reuses_existing_frontal_outward_scene():
    context,frame,feet=scene(0,15)
    context['metric_point_error_m']=.002
    context['body_frame_error_degrees']=1.
    for foot in feet:
        result=recover_yaw(**foot,context=context,frame_context=frame)
        expected=math.degrees(math.asin(.004/.25))+1
        assert result['status']=='measured'
        assert result['direction_bound_degrees']==pytest.approx(expected,abs=1e-8)
        assert result['outward_interval_degrees'][0]>0
