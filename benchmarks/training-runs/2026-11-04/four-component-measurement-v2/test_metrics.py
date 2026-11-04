import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('per_rep_metrics_v2',Path(__file__).with_name('metrics.py'))
metrics=importlib.util.module_from_spec(spec);spec.loader.exec_module(metrics)


def rep(name='S1',start=1,end=2,view='near_side_image_left'):
    return dict(id=name,view=view,source_window=[start,end],descent_start=[start,start+.1],
                bottom_reached=[start+.4,start+.5],conservative_low_core=[start+.5,start+.7])


def sample(i,eligible=True,match=True,dense=True,excluded=False):
    value=metrics.blank('hips');value.update(view_phase_expected=True,eligible=eligible,
        match=match if eligible else None,precondition_excluded=excluded,hip_back_pixels=3,knee_bend_change=15)
    return dict(id=str(i),rep_id='S1',dense_rate_sample=dense,hips=value,
                torso=metrics.blank('torso'),stance=metrics.blank('stance'),feet=metrics.blank('feet'))


def test_shared_boundary_belongs_only_to_later_rep():
    windows=[rep(),rep('S2',2,3)]
    assert metrics.rep_at(2,windows)['id']=='S2'
    assert metrics.rep_at(1.9,windows)['id']=='S1'
    assert metrics.rep_at(4,windows) is None


def test_wrong_view_and_phase_are_not_expected():
    r=rep()
    assert not metrics.phase_expected(r,'stance',1.2)
    assert metrics.phase_expected(r,'hips',1.4)
    assert not metrics.phase_expected(r,'hips',1.8)
    assert metrics.phase_expected(r,'torso',1.6)
    assert not metrics.phase_expected(r,'torso',1.2)


def test_missing_measurement_reduces_coverage_and_all_match():
    result=metrics.summarize([sample(0),sample(1,eligible=False)], [rep()])['reps'][0]['components']['hips']
    assert result['accepted']==1 and result['eligible_samples']==1
    assert result['eligible_coverage']==.5 and result['unavailable']==1
    assert result['all_eligible_matched'] and not result['all_matched']


def test_initial_bend_exclusion_is_not_missing_or_mismatch():
    result=metrics.summarize([sample(0,eligible=False,excluded=True),sample(1)], [rep()])['reps'][0]['components']['hips']
    assert result['phase_expected_samples']==2 and result['precondition_excluded_samples']==1
    assert result['expected_eligible_samples']==1 and result['eligible_coverage']==1
    assert result['all_matched']


def test_offgrid_anchor_cannot_improve_or_reduce_rate():
    result=metrics.summarize([sample(0),sample(1,match=False,dense=False)], [rep()])
    assert result['offgrid_samples_excluded']==1
    assert result['reps'][0]['components']['hips']['match_rate']==1
    assert result['reps'][0]['dense_samples']==1


def test_actual_mismatch_is_counted_and_nonapplicable_is_na():
    result=metrics.summarize([sample(0),sample(1,match=False)], [rep()])['reps'][0]['components']
    assert result['hips']['accepted']==1 and result['hips']['rejected']==1
    assert result['hips']['match_rate']==.5 and not result['hips']['all_matched']
    assert result['stance']['status']=='N/A' and result['feet']['status']=='N/A'


def test_wrong_view_row_cannot_silently_leave_rep_coverage():
    r=rep()
    trace=[dict(id='wrong-view',source_pts_seconds=1.2,view='front',dense_rate_sample=True,
                image_points=None,world_points=None,image_size=[640,360])]
    contract=dict(rep_windows=[r],stance_rules={},foot_min_visibility=.6)
    rows=metrics.build_samples(trace,contract,dict(observable=True,ratio=1),None)
    assert rows[0]['rep_id']=='S1'
    assert rows[0]['hips']['view_phase_expected']
    assert not rows[0]['hips']['eligible'] and rows[0]['hips']['reason']=='wrong_view_for_rep'
    result=metrics.summarize(rows,[r])['reps'][0]['components']['hips']
    assert result['unavailable']==1 and result['eligible_coverage']==0
    assert result['match_rate'] is None and not result['all_matched']


def test_empty_denominator_is_not_perfect_match():
    result=metrics.summarize([], [rep()])['reps'][0]['components']['hips']
    assert result['expected_eligible_samples']==0 and result['eligible_samples']==0
    assert result['match_rate'] is None and result['eligible_coverage'] is None
    assert not result['all_matched'] and not result['all_eligible_matched']
