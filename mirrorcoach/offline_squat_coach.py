"""Causal coaching decisions within explicitly supplied squat contexts.

This does not recognize exercises, views, resets or comparable positions.
It never accepts candidate messages, desired outcomes or scheduled cue times.
"""
from copy import deepcopy
import math

from mirrorcoach.hip_practice import assess as hip_assess
from mirrorcoach.stance_feedback import feedback_for as stance_feedback
from mirrorcoach.torso_inclination import feedback_for as torso_feedback


class OfflineSquatCoach:
    """One known squat exercise. New person/exercise requires a new instance.

    context_id must change on cuts/view/placement changes invalidating continuity.
    A stance match is retained only within that supplied placement context.
    """

    def __init__(self, *, stance_tolerance=.1, stable_samples=3, maximum_gap=.25):
        if not 0 < stance_tolerance < 1 or stable_samples < 1 or maximum_gap <= 0:
            raise ValueError('Positive stability settings and bounded tolerance required')
        self.tolerance = stance_tolerance
        self.stable_samples = stable_samples
        self.maximum_gap = maximum_gap
        self.previous_time = None
        self.context = None
        self.stance_run = 0
        self.stance_last = None
        self.stance_last_time = None
        self.stance_confirmed = None
        self.hips = {}
        self.torso_decided = False
        self.counter = 0

    def observe(self, timestamp, *, context_id, stance=None, hip=None, torso=None):
        if (isinstance(timestamp, bool) or not isinstance(timestamp, (int, float))
                or not math.isfinite(timestamp)
                or self.previous_time is not None and timestamp <= self.previous_time):
            raise ValueError('Finite strictly increasing observation time required')
        if not isinstance(context_id, str) or not context_id:
            raise ValueError('Explicit context identity required')
        # Validate scalar input before changing state.
        if stance is not None and (not isinstance(stance, (int, float))
                                   or isinstance(stance, bool)
                                   or not math.isfinite(stance) or stance <= 0):
            raise ValueError('Positive finite relative stance ratio required')
        if context_id != self.context:
            self.context = context_id
            self.hips = {}
            self.stance_run = 0
            self.stance_last = self.stance_last_time = self.stance_confirmed = None
        self.previous_time = timestamp
        events, raw = [], {}

        def emit(component, result):
            self.counter += 1
            events.append(dict(id=f'{component}-{self.counter}', component=component,
                               outcome=result['outcome'], message=result['message'],
                               evidence_time=timestamp, context_id=context_id,
                               evidence=deepcopy(result.get('evidence'))))

        if stance is not None:
            relationship = ('narrower' if stance < 1-self.tolerance else
                            'matches' if stance <= 1+self.tolerance else 'outside_action_scope')
            raw['stance'] = dict(relative_ratio=stance, relationship=relationship)
            if (relationship == self.stance_last and self.stance_last_time is not None
                    and timestamp-self.stance_last_time <= self.maximum_gap+1e-9):
                self.stance_run += 1
            else:
                self.stance_run = 1
            self.stance_last, self.stance_last_time = relationship, timestamp
            if (self.stance_run >= self.stable_samples
                    and relationship in ('narrower', 'matches')
                    and self.stance_confirmed != 'matches'
                    and relationship != self.stance_confirmed):
                self.stance_confirmed = relationship
                result = stance_feedback(relationship)
                result['evidence'] = dict(relative_ratio=stance, consecutive_samples=self.stance_run)
                emit('stance', result)
            raw['stance']['retained_relationship'] = self.stance_confirmed
        else:
            self.stance_last = self.stance_last_time = None
            self.stance_run = 0

        if hip is not None:
            identity = hip['bout_id']
            if identity not in self.hips:
                self.hips[identity] = dict(setup=deepcopy(hip['setup']), facing=hip['facing'], decided=False)
            state = self.hips[identity]
            if hip['setup'] != state['setup'] or hip['facing'] != state['facing']:
                raise ValueError('Hip setup/facing cannot change within a bout')
            try:
                result = hip_assess(state['setup'], hip['measurement'], exercise='bodyweight_squat', facing=state['facing'], minimum_bend=10)
                raw['hips'] = deepcopy(result)
                if not state['decided']:
                    state['decided'] = True
                    result = deepcopy(result)
                    if result['outcome'] == 'affirmation':
                        result['message'] = 'Good. You moved your hips back.'
                    result['evidence']['bout_id'] = identity
                    emit('hips', result)
            except ValueError as error:
                raw['hips'] = dict(unavailable_reason=str(error))

        if torso is not None:
            # An unfavourable first admitted input cannot be replaced by later praise.
            angle = torso['angle']
            if (isinstance(angle, bool) or not isinstance(angle, (int, float))
                    or not math.isfinite(angle)):
                raw['torso'] = dict(unavailable_reason='No finite admitted torso angle')
                return dict(events=events, raw=raw)
            first = not self.torso_decided
            self.torso_decided = True
            criterion = torso['criterion']
            try:
                result = torso_feedback(angle, criterion, exercise='bodyweight_squat',
                                        view_context=criterion['view_context'], position_context=criterion['position_context'])
                raw['torso'] = deepcopy(result)
                if first:
                    emit('torso', result)
            except ValueError as error:
                raw['torso'] = dict(unavailable_reason=str(error))
        return dict(events=events, raw=raw)
