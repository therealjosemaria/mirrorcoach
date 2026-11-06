import importlib.util
import json
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('michael_render',Path(__file__).with_name('render.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def rows():
    old=json.loads((mod.ROOT/'benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/MEDIA.json').read_text())
    events=[dict(message=e['message'],start=e['start'],duration=1) for e in old['intro_speech']+old['preserved_coaching']]
    return old,events


def test_preserves_cue_text_timing_and_nonoverlap():
    old,events=rows();assert mod.validate(events,old,old['duration'])
    events[0]['message']='changed'
    with pytest.raises(ValueError):mod.validate(events,old,old['duration'])


def test_rejects_overlap_and_caption_overrun():
    old,events=rows();events[0]['duration']=5
    with pytest.raises(ValueError):mod.validate(events,old,old['duration'])
