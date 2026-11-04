"""Select a usable hip-measurement leg at setup, then retain it for one bout."""
from copy import deepcopy

from mirrorcoach.hip_back_guidance import SELECTED, measure as _measure


RIGHT = (24, 26, 28, 30, 32)
_FROZEN_RULES = {
    'minimum_visibility': .8,
    'image_margin_pixels': 2,
    'minimum_segment_pixels': 10,
}


def _on_leg(points, size, rules, side):
    if side == 'left' or points is None or len(points) != 33:
        return _measure(points, size, rules)
    adapted = list(points)
    for destination, source in zip(SELECTED, RIGHT):
        adapted[destination] = list(points[source])
    return _measure(adapted, size, rules)


class LockedHipLeg:
    """Use only setup observability to select; never select again during measure().

    This wrapper neither detects context changes nor chooses coaching words.
    Callers must create a new instance for a new person, view or exercise bout.
    """

    __slots__ = ('_side', '_size', '_rules', '_setup_measurement')

    def __init__(self, setup_points, image_size, rules):
        if any(rules.get(key) != value for key, value in _FROZEN_RULES.items()):
            raise ValueError('Unchanged 0.8 visibility, 2px margin and 10px segments required')
        self._size = tuple(image_size)
        self._rules = deepcopy(rules)
        first = _on_leg(setup_points, self._size, self._rules, 'left')
        if first['observable']:
            self._side, self._setup_measurement = 'left', first
            return
        second = _on_leg(setup_points, self._size, self._rules, 'right')
        if not second['observable']:
            raise ValueError('No usable setup leg: left: ' + first['reason'] +
                             '; right: ' + second['reason'])
        self._side, self._setup_measurement = 'right', second

    @property
    def side(self):
        return self._side

    @property
    def indices(self):
        return SELECTED if self._side == 'left' else RIGHT

    @property
    def setup_measurement(self):
        return deepcopy(self._setup_measurement)

    def measure(self, points, image_size):
        if tuple(image_size) != self._size:
            raise ValueError('Changed image dimensions require a new setup instance')
        return _on_leg(points, self._size, self._rules, self._side)
