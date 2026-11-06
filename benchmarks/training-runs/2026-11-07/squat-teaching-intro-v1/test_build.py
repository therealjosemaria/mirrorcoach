import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('teaching_intro',Path(__file__).with_name('build.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def test_speech_schedule_is_ordered_spaced_and_nonoverlapping():
    result=mod.schedule([2,3,4,2])
    assert result[0]==(.4,2.4)
    assert all(result[i+1][0]-result[i][1]>=1.2-1e-9 for i in range(3))


def test_invalid_or_overlapping_timing_is_rejected():
    for values,gap in [([1,2,3],1.2),([1,2,3,0],1.2),([1,2,3,4],.5)]:
        with pytest.raises(ValueError):mod.schedule(values,gap)
