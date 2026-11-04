import importlib.util
from pathlib import Path
import pytest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('math_overlay',HERE/'render_overlay.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)


def sample(t,**extra):return {'source_pts_seconds':t,'dense_rate_sample':True,**extra}


def test_front_and_inverse_side_coordinates():
    assert r.native_point([.5,.5],'front',[640,360])==(320,180)
    p=[(21+341/2)/384,.5]
    assert r.native_point(p,'side',[384,192])==pytest.approx((320,180))
    assert r.native_point([-1,.5],'front',[640,360]) is None
    with pytest.raises(ValueError):r.native_point([.5,.5],'side',[640,360])


def test_reference_ray_and_dash_geometry():
    assert r.reference_ray((10,20),10,0)==pytest.approx((10,10))
    assert r.reference_ray((10,20),10,90)==pytest.approx((0,20))
    assert r.reference_ray((10,20),10,-30)==pytest.approx((15,11.3397459622))
    assert r.dashed_segments((0,0),(20,0),7,5)==[((0.,0.),(7.,0.)),((12.,0.),(19.,0.))]


def test_latest_past_never_uses_future_offgrid_or_stale_sample():
    rows=[sample(1,id='past'),sample(1.1,id='anchor',dense_rate_sample=False),sample(1.2,id='future')]
    assert r.latest_past(rows,1.15)['id']=='past'
    assert r.latest_past(rows,.9) is None
    assert r.latest_past(rows,1.5) is None
    assert not r.valid_view_time(63.6) and not r.valid_view_time(72.1)
    assert r.valid_view_time(64.2)


def test_rolling_counts_use_only_past_dense_correct_rep_and_admitted_phase():
    def row(t,**component):return sample(t,rep_id='F1',stance=component)
    rows=[row(1,eligible=True,match=True,view_phase_expected=True),
          row(1.1,eligible=False,match=None,view_phase_expected=True),
          row(1.2,eligible=False,match=None,view_phase_expected=True,precondition_excluded=True),
          row(1.3,eligible=True,match=False,view_phase_expected=True),
          row(2,eligible=True,match=False,view_phase_expected=True)]
    rows.append(dict(row(1.05,eligible=True,match=True,view_phase_expected=True),dense_rate_sample=False))
    result=r.rolling_counts(rows,'F1',1.4,'stance')
    assert result==dict(expected=3,eligible=2,accepted=1,rejected=1,unavailable=1)
    assert r.rolling_counts(rows,'S1',1.4,'stance')['expected']==0


def test_cue_and_repetition_selection_are_past_and_unscored_is_not_good():
    scheduled=[dict(start=2,end=3,message='actual')]
    assert r.active_cue(scheduled,1) is None
    assert r.active_cue(scheduled,2)['message']=='actual'
    assert r.active_cue(scheduled,3) is None
    reps=[dict(rep_id='S1',source_window=[1,2]),dict(rep_id='S2',source_window=[2,3])]
    assert r.current_rep(reps,2)[0]['rep_id']=='S2'
    assert r.current_rep(reps,.5)==(None,False)
    assert r.metric_status(dict(eligible=False,match=True,reason='wrong_view'))[0].startswith('N/A')
