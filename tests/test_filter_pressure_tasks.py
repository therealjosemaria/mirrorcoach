import copy
import pytest
from scripts.filter_pressure_tasks import filter_pressure_tasks


def test_filter_preserves_coach_content_order_and_exposure():
    rows=[dict(id='c',task='coach',target={'cue':'Feet positioned for the selected stance'}),dict(id='p',task='pressure')]
    steps=[dict(example=k,pass_number=1) for k in ['p','c','p','c']];original=copy.deepcopy(rows)
    kept,order=filter_pressure_tasks(rows,steps)
    assert kept==[rows[0]] and rows==original
    assert [r['example'] for r in order]==['c','c']
    assert [r['control_update_position'] for r in order]==[2,4]


def test_do_not_filter_visible_foot_cue_by_keyword():
    rows=[dict(id='pressure-word-in-source',kind='new',target={'cue':'Place the feet comfortably'})]
    kept,order=filter_pressure_tasks(rows,[dict(example=rows[0]['id'],pass_number=1)])
    assert kept==rows and len(order)==1


def test_unknown_task_or_step_fails():
    with pytest.raises(ValueError):filter_pressure_tasks([dict(id='x',task='unreviewed')],[])
    with pytest.raises(ValueError):filter_pressure_tasks([dict(id='x',task='coach')],[dict(example='missing',pass_number=1)])
