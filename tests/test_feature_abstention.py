"""Invalid features must not masquerade as visible posture measurements."""
import pytest

from mirrorcoach.posture import PostureReference
from mirrorcoach.reference import KEYS, DirectionalReferenceTracker, ReferenceTracker


@pytest.mark.parametrize('field,value', [
    ('left_knee_visibility', float('nan')),
    ('left_knee_visibility', float('inf')),
    ('left_knee_visibility', None),
    ('left_knee_visibility', 1.01),
    ('left_knee_visibility', 'visible'),
    ('left_knee_visibility', True),
    ('left_knee_degrees', -1),
    ('left_knee_degrees', 181),
    ('left_knee_degrees', float('nan')),
    ('left_knee_degrees', None),
    ('left_knee_degrees', '170'),
])
def test_invalid_features_abstain_in_every_consumer(field, value):
    reference = {'times': [0., .1, .2], 'poses': [[0.] * 4, [1.] * 4, [0.] * 4],
                 'top': [170.] * 4, 'scales': [100.] * 4,
                 'boundaries': {'descent_start': 0., 'bottom_reached': .1,
                                'ascent_start': .1, 'standing_reached': .2}}
    model = {'feature_keys': list(KEYS), 'banks': [
        {'phase': 'standing', 'reference_seconds': 0., 'mean': [170.] * 4,
         'precision': [[float(i == j) for j in range(4)] for i in range(4)]}]}
    row = {'seconds': 0., **{key: 170. for key in KEYS},
           **{key.replace('_degrees', '_visibility'): .9 for key in KEYS}}
    for tracker in (ReferenceTracker(reference), DirectionalReferenceTracker(reference, top_settle_seconds=0)):
        assert tracker.update(row)['phase'] == 'standing'
        invalid = {**row, 'seconds': .1, field: value}
        assert tracker.update(invalid)['phase'] == 'unknown'
    assert PostureReference(model).score({**row, field: value}, 'standing')['distance'] is None
