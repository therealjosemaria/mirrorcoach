import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('alignment',Path(__file__).parents[1]/'scripts/align_squat_reference.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def rows():
    values=[170,170,150,120,90,70,70,90,120,150,170,170]
    return [{'seconds':i*.1,**{k:float(v) for k in m.KEYS}} for i,v in enumerate(values)]


def test_template_alignment_preserves_query_time_scaling():
    source=rows();reference=m.build_reference(source,dict(zip(m.EVENTS,(.1,.5,.6,1.))))
    original=m.infer(source,reference)[0]
    slow=m.infer([{**r,'seconds':r['seconds']*2} for r in source],reference)[0]
    assert original['boundaries']['bottom_reached']==pytest.approx(.5)
    assert slow['durations_seconds']['descent']==pytest.approx(2*original['durations_seconds']['descent'])
    assert slow['durations_seconds']['total']==pytest.approx(2*original['durations_seconds']['total'])


def test_partial_cannot_invent_a_standing_endpoint():
    source=rows();reference=m.build_reference(source,dict(zip(m.EVENTS,(.1,.5,.6,1.))))
    result=m.infer(source[:9],reference)[0]
    assert result['boundaries']['standing_reached'] is None
    assert result['durations_seconds']['ascent'] is None


def test_missing_pose_or_capture_gap_cannot_complete_a_cycle():
    source=rows();reference=m.build_reference(source,dict(zip(m.EVENTS,(.1,.5,.6,1.))))
    broken=[dict(r) for r in source];broken[6][m.KEYS[0]]=None
    assert all(not p['fully_bounded_cycle'] for p in m.infer(broken,reference))
    broken=[dict(r) for r in source]
    for r in broken[6:]:r['seconds']+=1
    assert all(not p['fully_bounded_cycle'] for p in m.infer(broken,reference))


def test_duplicate_time_and_invalid_reference_rejected():
    source=rows();marks=dict(zip(m.EVENTS,(.1,.5,.6,1.)))
    source[-1]['seconds']=source[-2]['seconds']
    with pytest.raises(ValueError):m.build_reference(source,marks)
    with pytest.raises(ValueError):m.align([],[(0,0,0,0)])


def test_long_bottom_hold_is_measured_in_query_clock():
    source=rows();reference=m.build_reference(source,dict(zip(m.EVENTS,(.1,.5,.6,1.))))
    extended=source[:6]+[dict(source[5]) for _ in range(10)]+source[6:]
    extended=[{**r,'seconds':i*.1} for i,r in enumerate(extended)]
    result=m.infer(extended,reference)[0]
    assert result['durations_seconds']['bottom_hold']==pytest.approx(1.1,abs=.1)
