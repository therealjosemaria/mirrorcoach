import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('reference_run_features',Path(__file__).with_name('features.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def points():
    p=[[.5,.5,0,1] for _ in range(33)]
    for i,xy in {11:(.35,.2),12:(.37,.2),23:(.5,.5),24:(.52,.5),25:(.35,.65),27:(.5,.85),29:(.51,.86),31:(.45,.86)}.items():p[i][:2]=xy
    return p


def test_projection_features_exclude_torso_target_and_reflection_is_consistent():
    p=points();a=mod.extract(p,[400,400],facing='image_left')
    mirror=[[1-x,y,z,v] for x,y,z,v in p];b=mod.extract(mirror,[400,400],facing='image_right')
    assert a['features']==pytest.approx(b['features'])
    assert a['torso_degrees']==pytest.approx(b['torso_degrees'])
    p[11][0]+=.05;p[12][0]+=.05
    changed=mod.extract(p,[400,400],facing='image_left')
    assert changed['features']==a['features']
    assert changed['torso_degrees']!=a['torso_degrees']


def test_scale_translation_and_visibility():
    p=points();a=mod.extract(p,[400,400],facing='image_left')
    shifted=[[x+.02,y+.01,z,v] for x,y,z,v in p]
    b=mod.extract(shifted,[800,800],facing='image_left')
    assert a['features']==pytest.approx(b['features'])
    assert a['torso_degrees']==pytest.approx(b['torso_degrees'])
    assert b['sensitivity_degrees']<a['sensitivity_degrees']
    p[27][3]=.2
    with pytest.raises(ValueError,match='visible'):mod.extract(p,[400,400],facing='image_left')


def test_static_bottom_reference_does_not_require_standing_before_it():
    p=points()
    assert mod.select_static_side(p,[400,400],facing='image_left')=='left'
    assert mod.extract(p,[400,400],facing='image_left')['features'][0]<150
