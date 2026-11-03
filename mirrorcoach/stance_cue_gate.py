"""Causal one-cue setup gate. No reference labels or future observations."""
import math
from .stance_reference import CUE


class StanceCueGate:
    def __init__(self):
        self.previous=None
        self.narrow_run=0
        self.emitted=False

    def update(self, timestamp, relationship):
        if not math.isfinite(timestamp) or (self.previous is not None and timestamp<=self.previous):
            raise ValueError('Finite strictly increasing timestamps required')
        if relationship not in {'narrower','matches','unobservable'}:raise ValueError('Unsupported relation')
        gap=self.previous is not None and timestamp-self.previous>.15
        self.previous=timestamp
        self.narrow_run=self.narrow_run+1 if relationship=='narrower' and not gap else 1 if relationship=='narrower' else 0
        if self.narrow_run>=3 and not self.emitted:
            self.emitted=True
            return CUE
        return None
