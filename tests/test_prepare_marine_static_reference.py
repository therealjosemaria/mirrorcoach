import pytest
from scripts.prepare_marine_static_reference import first_reference_frames


def test_reviewed_clip_clock_preserved_with_explicit_source_offset():
    result=first_reference_frames([i/16 for i in range(224)])
    assert len(result)==45 and result[-1]['source_pts_seconds']==2.75
    assert result[0]['original_playback_seconds']==17.
    assert result[-1]['original_playback_seconds']==19.75


def test_wrong_frame_rate_or_short_clip_rejected():
    with pytest.raises(ValueError):first_reference_frames([i/30 for i in range(224)])
    with pytest.raises(ValueError):first_reference_frames([0.])
