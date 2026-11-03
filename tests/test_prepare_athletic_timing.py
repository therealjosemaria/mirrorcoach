import pytest
from scripts.prepare_athletic_timing import select_native_times


def test_native_grid_is_fixed_unique_and_preserves_pts():
    times=[i/30 for i in range(810)]
    rows=select_native_times(times)
    assert len(rows)==31 and len({r['native_frame_index'] for r in rows})==31
    assert rows[0]['source_pts_seconds']==22.8 and rows[-1]['source_pts_seconds']==25.8
    assert all(r['source_pts_seconds']==times[r['native_frame_index']] for r in rows)


def test_missing_or_nonchronological_frames_rejected():
    with pytest.raises(ValueError):select_native_times([23.,22.])
    with pytest.raises(ValueError):select_native_times([0.,1.])
