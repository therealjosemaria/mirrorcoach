"""Causal selected-exercise context and one teaching delivery per exercise."""
from copy import deepcopy
import math

from .exercise_context_teaching import offer_instruction


class ContextCoach:
    def __init__(self):
        self.context = dict(known=False, exercise=None, window='unknown')
        self.observation = dict(phase='unobservable', relationship='cannot_assess', observable=False)
        self.previous_time = None
        self.delivered = False

    def update(self, event):
        timestamp = event['timestamp']
        if not math.isfinite(timestamp) or (self.previous_time is not None and timestamp <= self.previous_time):
            raise ValueError('Finite strictly increasing event times required')
        kind = event['kind']
        if kind not in {'select_exercise', 'set_started', 'set_finished', 'end_exercise', 'observation', 'tick'}:
            raise ValueError('Unsupported replay event')
        if kind in {'set_started', 'set_finished'} and (
                not self.context['known'] or self.context['window'] == 'ended'):
            raise ValueError('A selected ongoing exercise is required')
        if kind == 'select_exercise':
            exercise = event['exercise']
            if not isinstance(exercise, str) or not exercise:
                raise ValueError('Explicit selected exercise required')
            same_active = (self.context['known'] and self.context['exercise'] == exercise and
                           self.context['window'] != 'ended')
            if not same_active:
                self.context = dict(known=True, exercise=exercise, window='preparing')
                self.delivered = False
        elif kind == 'set_started':
            self.context['window'] = 'in_set'
        elif kind == 'set_finished':
            self.context['window'] = 'between_sets'
        elif kind == 'end_exercise':
            self.context['window'] = 'ended'
        elif kind == 'observation':
            self.observation = deepcopy(event['visual_observation'])
        self.previous_time = timestamp
        candidate = offer_instruction(self.context, self.observation)
        delivery = None
        if candidate['eligible'] and not self.delivered:
            delivery = dict(timestamp=timestamp, cue=candidate['cue'],
                            purpose=candidate['instruction_purpose'], exercise=self.context['exercise'])
            self.delivered = True
        return dict(timestamp=timestamp, event=kind, context=deepcopy(self.context),
                    candidate=candidate, delivery=delivery,
                    repeat_suppressed=bool(candidate['eligible'] and delivery is None))
