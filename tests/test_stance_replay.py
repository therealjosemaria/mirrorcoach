import pytest
from scripts.render_stance_replay import replay_clock


def test_replay_clock_preserves_native_spacing_and_one_event():
    rows=[dict(source_pts_seconds=11+i*.1001,emitted_cue='cue' if i==2 else None) for i in range(4)]
    clock=replay_clock(rows)
    assert clock['delay']==pytest.approx(.2002) and clock['duration']==pytest.approx(.4004)
    rows[-1]['source_pts_seconds']+=.04
    with pytest.raises(ValueError):replay_clock(rows)
