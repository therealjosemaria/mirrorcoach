import math
import numpy as np
import pytest
from mirrorcoach.directional_coordination import (
    bend_plane_proxy, support_plane_coordination, orientation_error_bound,
    rigid_segment_error_lower_bound, frame_support, projected_axis_length)


def geometry(theta=0):
    # Bend in XY; foot turns out of that plane toward Z.
    r=math.radians(theta)
    return [np.array(v,dtype=float) for v in
            ([0,1,0],[0,0,0],[1,0,0],[0,0,0],[math.cos(r),0,math.sin(r)])]


@pytest.mark.parametrize("theta",[0,30,90])
def test_exact_proxy(theta):
    r=bend_plane_proxy(*geometry(theta),positional_error_upper=0)
    assert r["angle_degrees"]==pytest.approx(theta)
    assert r["error_bound_degrees"]==0


def test_proxy_rigid_transform_and_scale():
    p=geometry(30)
    q,_=np.linalg.qr(np.array([[1.,2,3],[2,0,1],[4,1,0]]))
    transformed=[3*q@x+[2,7,-4] for x in p]
    assert bend_plane_proxy(*transformed)["angle_degrees"]==pytest.approx(30)


@pytest.mark.parametrize("which",[2,4])
def test_degenerate_proxy(which):
    p=geometry()
    p[which]=p[0].copy() if which==2 else p[3].copy()
    assert bend_plane_proxy(*p)["status"]=="degenerate_geometry"


def test_no_error_guarantee_from_coordinates_alone():
    r=bend_plane_proxy(*geometry(30))
    assert r["interval_degrees"]==[0,90]
    assert r["error_bound_degrees"] is None


def test_conditional_bound_contains_seeded_coordinate_perturbations():
    rng=np.random.default_rng(4101);p=geometry(30);eps=.005
    r=bend_plane_proxy(*p,positional_error_upper=eps)
    for _ in range(250):
        d=rng.normal(size=(5,3));d/=np.linalg.norm(d,axis=1)[:,None]
        d*=rng.uniform(0,eps,size=(5,1))
        actual=bend_plane_proxy(*(np.array(p)+d))["angle_degrees"]
        assert r["interval_degrees"][0] <= actual <= r["interval_degrees"][1]


def test_large_error_cannot_certify():
    assert bend_plane_proxy(*geometry(30),positional_error_upper=1)["error_bound_degrees"] is None


def test_plane_coordination_and_missing_calibration():
    args=([1,1,0],[0,0,0],[0,1,0],[0,0,0],[0,0,0],[1,0,0])
    assert support_plane_coordination(*args)["signed_degrees"] is None
    assert support_plane_coordination(*args,support_normal=[0,0,1])["signed_degrees"] is None
    r=support_plane_coordination(*args,support_normal=[0,0,1],registered_frame=True,positional_error_upper=0)
    assert r["signed_degrees"]==pytest.approx(0)
    assert r["error_bound_degrees"]==0


def test_signed_plane_geometry_and_zero_travel():
    args=([0,2,0],[0,0,0],[0,1,0],[0,0,0],[0,0,0],[1,0,0])
    r=support_plane_coordination(*args,support_normal=[0,0,1],registered_frame=True)
    assert r["signed_degrees"]==pytest.approx(90)
    assert r["status"]=="uncertified_motion"
    args=list(args);args[0]=args[2]
    assert support_plane_coordination(*args,support_normal=[0,0,1],registered_frame=True)["signed_degrees"] is None


def test_equal_projection_and_bones_do_not_fix_proxy():
    roots=np.roots([1.0025,-8,15.84])
    h=np.array([0,.5,4]);a=np.array([0,-.5,4])
    heel=np.array([-.075,-.5,3.875]);toe=np.array([.075,-.5,4.125])
    knees=[np.array([.05*z,0,z]) for z in roots]
    np.testing.assert_allclose(knees[0][:2]/knees[0][2],knees[1][:2]/knees[1][2])
    for endpoint in (h,a):
        assert np.linalg.norm(endpoint-knees[0])==pytest.approx(np.linalg.norm(endpoint-knees[1]))
    angles=[bend_plane_proxy(h,k,a,heel,toe)["angle_degrees"] for k in knees]
    assert max(angles)-min(angles)>56


def test_support_requires_visible_in_frame_finite_points():
    w=np.zeros((33,4));i=np.zeros((33,4));w[:,3]=i[:,3]=1
    assert frame_support(w,i,[23,25,27,29,31])
    i[31,0]=1.01
    assert not frame_support(w,i,[23,25,27,29,31])
    i[31,0]=.5;w[31,3]=.59
    assert not frame_support(w,i,[23,25,27,29,31])


def test_pixel_metric_uses_source_aspect_and_bound():
    i=np.zeros((33,4));i[31,:2]=[.1,.1]
    assert projected_axis_length(i,29,31,width=1920,height=1080)==pytest.approx(math.hypot(192,108))
    assert orientation_error_bound(10,2)==pytest.approx(math.degrees(math.asin(.2)))
    assert orientation_error_bound(1,2) is None


def test_bone_range_only_lower_bound_and_budget_validation():
    assert rigid_segment_error_lower_bound([.3,.38,.34])==pytest.approx(.02)
    with pytest.raises(ValueError):
        bend_plane_proxy(*geometry(),positional_error_upper=-1)
    with pytest.raises(ValueError):
        rigid_segment_error_lower_bound([.3])

def test_support_plane_rotation_scale_invariance_and_conditional_noise():
    args=np.array([[0,2,0],[0,0,0],[0,1,0],[0,0,0],[0,0,0],[1,0,0]],float)
    normal=np.array([0,0,1.])
    q,_=np.linalg.qr(np.array([[1.,2,3],[2,0,1],[4,1,0]]))
    # QR may reflect; signed angle follows normal handedness under proper rotation.
    if np.linalg.det(q)<0:q[:,0]*=-1
    r=support_plane_coordination(*(3*args@q.T+[2,7,-4]),support_normal=q@normal,registered_frame=True,positional_error_upper=0)
    assert r["signed_degrees"]==pytest.approx(90)
    eps=.001
    cert=support_plane_coordination(*args,support_normal=normal,registered_frame=True,positional_error_upper=eps)
    rng=np.random.default_rng(4102)
    for _ in range(100):
        d=rng.normal(size=(6,3));d/=np.linalg.norm(d,axis=1)[:,None]
        d*=rng.uniform(0,eps,size=(6,1))
        v=support_plane_coordination(*(args+d),support_normal=normal,registered_frame=True)["signed_degrees"]
        assert abs(v-90)<=cert["error_bound_degrees"]


def test_one_occluded_foot_does_not_invalidate_other_leg():
    w=np.zeros((33,4));i=np.zeros((33,4));w[:,3]=i[:,3]=1
    w[31,3]=.1
    assert not frame_support(w,i,[23,25,27,29,31])
    assert frame_support(w,i,[24,26,28,30,32])
