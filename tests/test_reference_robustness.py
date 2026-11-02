import pytest

from scripts.audit_reference_robustness import transform


def test_clock_and_visibility_controls_preserve_original_geometry_and_cache():
    original=[{'seconds':t,'left_knee_degrees':100.,'left_knee_visibility':.9} for t in (0.,.1,.2,.3,.4)]
    faster=transform(original,'faster',(.1,.3))
    assert faster[-1]['seconds']==pytest.approx(.3)
    assert original[-1]['seconds']==.4
    assert all(r['left_knee_degrees']==100 for r in faster)
    masked=transform(original,'confidence_mask',(.1,.3))
    assert masked[1]['left_knee_visibility']==0
    assert original[1]['left_knee_visibility']==.9
    assert [r['seconds'] for r in transform(original,'packet_gap',(.1,.3))]==[0.,.4]
    with pytest.raises(ValueError):transform(original,'unknown',(.1,.3))
