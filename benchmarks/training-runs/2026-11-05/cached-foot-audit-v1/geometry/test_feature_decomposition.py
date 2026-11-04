import importlib.util
import math
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('feature_decomposition',Path(__file__).with_name('feature_decomposition.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_component_matches_explicit_plane_geometry():
    assert module.component((1,0,1),(0,-1,0),(1,0,0)) == pytest.approx(1/math.sqrt(2))


def test_eight_combinations_have_complete_fixed_factor_labels():
    first={'foot':(1,0,1),'up':(0,-1,0),'lateral':(1,0,0)}
    last={'foot':(-1,0,1),'up':(0,-1,0),'lateral':(1,0,0)}
    rows=module.factorial(first,last)
    assert len(rows)==8
    assert len({(r['foot_frame'],r['up_frame'],r['lateral_frame']) for r in rows})==8
    assert rows[0]['model_left_component']>0 and rows[-1]['model_left_component']<0


@pytest.mark.parametrize('vector',[(0,0,0),(math.nan,0,0),(1,2)])
def test_invalid_vectors_stop(vector):
    with pytest.raises(ValueError):module.unit(vector)


def test_parallel_perspective_counterexample_is_positive_without_toe_out():
    result=module.parallel_perspective_control()
    assert result['parallel_equal_3d_directions']
    assert result['gap_pixels']>0 and result['normalized_projected_gap']>0
    assert result['synthetic_points']['heels'][0][2]>result['synthetic_points']['toes'][0][2]
