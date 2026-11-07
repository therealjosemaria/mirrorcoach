import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('natural_render', Path(__file__).with_name('render.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def rows(durations):
    return [{'message':str(i), 'duration':d, 'path':'unused'} for i,d in enumerate(durations)]


def test_schedule_is_ordered_and_never_precedes_evidence():
    events = module.schedule(rows([2, 3, 4, 1, 1.5]))
    assert events[3]['start'] >= 7.4
    assert events[4]['start'] >= 19.3
    for left, right in zip(events, events[1:]):
        assert left['start'] + left['duration'] <= right['start']


def test_schedule_refuses_feedback_that_cannot_fit():
    with pytest.raises(ValueError):
        module.schedule(rows([8, 8, 8, 1, 1]))
