import math
import json

import pytest

from mirrorcoach.reference import KEYS,ReferenceTracker,DirectionalReferenceTracker


def reference():
    return {'times':[0.,.1,.2,.3,.4,.5,.6],
            'poses':[(0,0,0,0),(.2,)*4,(.6,)*4,(1.,)*4,(.6,)*4,(.2,)*4,(0,0,0,0)],
            'top':[170]*4,'scales':[100]*4,
            'boundaries':{'descent_start':.1,'bottom_reached':.3,'ascent_start':.4,'standing_reached':.6}}


def rows():
    return [{'seconds':i*.1,**dict(zip(KEYS,[170-100*x for x in p])),
             **{k.replace('_degrees','_visibility'):.9 for k in KEYS}}
            for i,p in enumerate(reference()['poses']*3)]


def test_causal_outputs_are_prefix_invariant():
    full_tracker=ReferenceTracker(reference());full=[full_tracker.update(r) for r in rows()]
    for end in range(1,len(full)):
        tracker=ReferenceTracker(reference())
        assert [tracker.update(r) for r in rows()[:end]]==full[:end]
    assert all(math.isfinite(r['normalized_distance']) for r in full)
    json.dumps(full,allow_nan=False)


def test_tracking_gap_resets_and_requires_visible_start():
    tracker=ReferenceTracker(reference())
    for r in rows()[:4]:tracker.update(r)
    output=tracker.update({**rows()[4],'seconds':2.})
    assert output['phase']=='unknown' and output['generation']==1
    assert tracker.update({**rows()[3],'seconds':2.1})['status']=='awaiting_reference_start'
    assert tracker.update({**rows()[0],'seconds':2.2})['phase']=='standing'


def test_residuals_are_signed_geometry_not_a_good_form_score():
    tracker=ReferenceTracker(reference());row=rows()[0];row[KEYS[0]]-=5
    result=tracker.update(row)
    assert result['signed_angle_residual_degrees'][KEYS[0]]==pytest.approx(-5)
    assert result['normalized_distance']>0
    assert 'form_score' not in result


def test_invalid_visibility_and_duplicate_timestamps_rejected():
    tracker=ReferenceTracker(reference());row=rows()[0];row['left_knee_visibility']=.1
    assert tracker.update(row)['phase']=='unknown'
    with pytest.raises(ValueError):tracker.update(row)


def test_optional_settling_scales_with_observed_descent_and_resets_after_gap():
    source=rows();baseline=[];scaled=[]
    for scale,outputs in ((1.,baseline),(1.5,scaled)):
        tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=.1,reference_descent_seconds=.3)
        outputs.extend(tracker.update({**r,'seconds':r['seconds']*scale})['phase'] for r in source)
    assert baseline==scaled
    tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=.1,reference_descent_seconds=.3)
    for row in source[:5]:tracker.update(row)
    assert tracker.descent_elapsed is not None
    tracker.update({**source[0],'seconds':2.})
    assert tracker.descent_started_at is None and tracker.descent_elapsed is None
    for value in (0.,-1.,float('nan'),float('inf')):
        with pytest.raises(ValueError):DirectionalReferenceTracker(reference(),top_settle_seconds=.1,reference_descent_seconds=value)


def test_optional_top_turn_closes_short_top_but_not_small_jitter():
    def run(progress,enabled):
        tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=5.,confirm_top_reversal=enabled)
        outputs=[]
        for i,p in enumerate(progress):
            row={'seconds':i*.1,**{k:170.-100*p for k in KEYS},**{k.replace('_degrees','_visibility'):.9 for k in KEYS}}
            outputs.append(tracker.update(row)['phase'])
        return outputs,tracker
    prefix=[0.,.2,.6,1.,.6,.2,0.]
    assert run(prefix+[.01,.025],True)[0][-1]=='standing'
    assert run(prefix+[.01,.025],False)[0][-1]=='ascent'
    assert run(prefix+[.01,.005,.015],True)[0][-1]=='ascent'
    _,tracker=run(prefix,True)
    assert tracker.near_top_minimum==0.
    tracker.update({'seconds':3.,**{k:170. for k in KEYS},**{k.replace('_degrees','_visibility'):.9 for k in KEYS}})
    assert tracker.near_top_minimum is None


def test_directional_tracker_has_ordered_phases_and_prefix_invariance():
    source=rows();tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=0)
    full=[tracker.update(r) for r in source]
    phases=[r['phase'] for r in full]
    assert 'bottom_hold' in phases and 'ascent' in phases
    assert phases[-1]=='standing'
    for end in range(1,len(source)):
        tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=0)
        assert [tracker.update(r) for r in source[:end]]==full[:end]
    json.dumps(full,allow_nan=False)


def test_directional_hold_uses_elapsed_time_and_gap_resets():
    source=rows()[:7];tracker=DirectionalReferenceTracker(reference(),top_settle_seconds=.2)
    for row in source:result=tracker.update(row)
    assert result['phase']=='ascent'
    assert tracker.update({**source[-1],'seconds':.8})['phase']=='standing'
    assert tracker.update({**source[3],'seconds':2.})['phase']=='unknown'
    assert tracker.update({**source[3],'seconds':2.1})['status']=='awaiting_reference_start'


def measurement_tracker():
    return DirectionalReferenceTracker(reference(),top_settle_seconds=0,
        minimum_turn_excursion=.1,relative_motion=True,resume_descent=True)


def test_shallow_motion_is_measured_without_erasing_posture_difference():
    source=rows()[:7]
    for row in source:
        for k in KEYS:row[k]=170-.35*(170-row[k])-9
    tracker=measurement_tracker();outputs=[tracker.update(r) for r in source]
    assert 'bottom_hold' in [r['phase'] for r in outputs]
    assert 'ascent' in [r['phase'] for r in outputs]
    assert outputs[-1]['phase']=='standing'
    assert outputs[0]['signed_angle_residual_degrees'][KEYS[0]]==pytest.approx(-9)


def test_depth_independent_measurement_rejects_jitter_and_preserves_holds():
    tracker=measurement_tracker()
    for i in range(100):
        row={**rows()[0],'seconds':i*.1}
        for k in KEYS:row[k]+=math.sin(i)*2
        assert tracker.update(row)['phase']=='standing'
    source=rows()[:7];held=source[:4]+[dict(source[3]) for _ in range(20)]+source[4:]
    held=[{**r,'seconds':i*.1} for i,r in enumerate(held)]
    tracker=measurement_tracker();outputs=[tracker.update(r) for r in held]
    hold_times=[r['seconds'] for r in outputs if r['phase']=='bottom_hold']
    assert max(hold_times)-min(hold_times)>=1.8
    for end in (5,len(held)//2,len(held)-1):
        tracker=measurement_tracker()
        assert [tracker.update(r) for r in held[:end]]==outputs[:end]
    row={**rows()[1],'seconds':float('nan')}
    with pytest.raises(ValueError):tracker.update(row)
