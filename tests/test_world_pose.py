import importlib.util
import math
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('world_pose',Path(__file__).parents[1]/'scripts/audit_world_pose.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def test_3d_angle_invariant_to_rigid_rotation_translation_and_uniform_scale():
    points=((0.,0.,0.),(0.,1.,0.),(1.,1.,0.))
    def transform(p):
        x,y,z=p;t=.7
        return (3+2*(math.cos(t)*x+math.sin(t)*z),5+2*y,7+2*(-math.sin(t)*x+math.cos(t)*z))
    assert m.angle3(*points)==pytest.approx(90)
    assert m.angle3(*(transform(p) for p in points))==pytest.approx(90)
    assert m.angle3((0,0,0),(0,1,0),(0,2,0))==pytest.approx(180)


def test_degenerate_or_nonfinite_angles_rejected():
    with pytest.raises(ValueError):m.angle3((0,0,0),(0,0,0),(1,1,1))
    with pytest.raises(ValueError):m.angle3((0,0,0),(0,1,0),(float('nan'),1,0))


def test_world_feature_visibility_and_image_boundary_masking():
    world=[[0.,0.,0.,.9] for _ in range(33)]
    image=[[.5,.5,0.,.9] for _ in range(33)]
    for i,xyz in zip((23,25,27),((0,0,0),(0,1,0),(1,1,0))):world[i][:3]=xyz
    assert m.world_features(world,image)['left_knee_degrees']==pytest.approx(90)
    world[27][3]=.1
    assert m.world_features(world,image)['left_knee_degrees'] is None
    world[27][3]=.9;image[27][0]=1.2
    assert m.world_features(world,image)['left_knee_degrees'] is None


def test_articulated_change_is_not_erased_by_invariance():
    assert m.angle3((0,0,0),(0,1,0),(1,1,0)) != m.angle3((0,0,0),(0,1,0),(0,2,0))
