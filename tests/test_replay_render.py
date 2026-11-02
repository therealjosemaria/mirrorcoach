import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('render_replay',Path(__file__).parents[1]/'scripts/render_component_replay.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def test_display_does_not_reveal_future_or_censored_completed_records():
    records=[{'generated_at':2.4,'fully_bounded_cycle':True},
             {'generated_at':5.5,'fully_bounded_cycle':True},
             {'generated_at':6.,'fully_bounded_cycle':False}]
    assert m.visible_records(records,2.3)==[]
    assert m.visible_records(records,2.4)==records[:1]
    assert m.visible_records(records,5.5)==records[:2]
    assert m.visible_records(records,10.)==records[:2]
