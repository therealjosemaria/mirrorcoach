import importlib.util
from pathlib import Path
import math

import pytest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cached_torso_measurement',HERE/'measure_cached.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def pose(shoulder,hip,size):
    points=[[.5,.5,0.,1.] for _ in range(33)]
    for i in (11,12):points[i]=[shoulder[0]/size[0],shoulder[1]/size[1],0.,1.]
    for i in (23,24):points[i]=[hip[0]/size[0],hip[1]/size[1],0.,1.]
    return points


def identity(size):return dict(native_size_wh=size,scale_xy=[1,1],pad_left_top=[0,0],crop_xywh_native=[0,0,*size])


def test_vertical_and_sign_convention():
    size=[400,200]
    vertical=m.inspect_angle(pose([200,50],[200,150],size),size,identity(size),'image_left','normalized_image_static2d')
    assert vertical['native_forward_positive_degrees']==0
    left=m.inspect_angle(pose([100,50],[200,150],size),size,identity(size),'image_left','normalized_image_static2d')
    assert left['native_signed_degrees_from_image_vertical']==pytest.approx(-45)
    assert left['native_forward_positive_degrees']==pytest.approx(45)
    right=m.inspect_angle(pose([300,50],[200,150],size),size,identity(size),'image_right','normalized_image_static2d')
    assert right['native_forward_positive_degrees']==pytest.approx(45)


def test_inverse_anisotropic_resize_and_padding():
    # Native vector(-100,-100) becomes delivered(-50,-25);normalised xy alone would be wrong.
    size=[200,100];points=pose([70,32.5],[120,57.5],size)
    transform=dict(native_size_wh=[400,400],scale_xy=[.5,.25],pad_left_top=[20,20],crop_xywh_native=[0,0,400,400])
    result=m.inspect_angle(points,size,transform,'image_left','normalized_image_static2d')
    assert result['delivered_signed_degrees_from_image_vertical']==pytest.approx(-math.degrees(math.atan2(50,25)))
    assert result['native_forward_positive_degrees']==pytest.approx(45)


def test_degenerate_world_and_out_of_image_rejected():
    size=[100,100]
    with pytest.raises(ValueError):m.inspect_angle(pose([50,50],[50,50],size),size,identity(size),'image_left','normalized_image_static2d')
    with pytest.raises(ValueError):m.inspect_angle(pose([50,20],[50,80],size),size,identity(size),'image_left','smoothed_world')
    with pytest.raises(ValueError):m.inspect_angle(pose([-2,20],[50,80],size),size,identity(size),'image_left','normalized_image_static2d')


def test_existing_visibility_gate_is_not_correctness_cutoff():
    size=[100,100];points=pose([40,20],[50,80],size);points[11][3]=.59
    result=m.inspect_angle(points,size,identity(size),'image_left','normalized_image_static2d')
    assert result['existing_measurement_visibility_gate']==.6
    assert result['native_forward_positive_degrees'] is None
