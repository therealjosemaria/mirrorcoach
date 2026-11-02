"""Past-only coaching arbitration; candidate corrections are not expert labels."""
import math


CORRECTION_KINDS = frozenset(('reference_adjustment', 'reference_pace_adjustment', 'setup_instruction'))


class CoachingSession:
    """Consume source-bound per-repetition reviews, never a future visual summary.

    Counts are measured eligible cycles, not validated human rep/set totals.
    Two observations and eight seconds are explicit research policies.
    """

    def __init__(self, *, confirmations=2, reminder_seconds=8.):
        if type(confirmations) is not int or confirmations < 1:
            raise ValueError('Positive integer confirmation count required')
        if not math.isfinite(reminder_seconds) or reminder_seconds < 0:
            raise ValueError('Nonnegative finite reminder interval required')
        self.confirmations = confirmations
        self.reminder_seconds = reminder_seconds
        self.source = None
        self.clock = -1.
        self.last_rep = None
        self.measured_reps = 0
        self.streaks = {}
        self.spoken_at = {}
        self.busy_until = -1.

    def update(self, review):
        source = review.get('source_video_sha256')
        clock = review.get('last_input_seconds')
        if not isinstance(source, str) or not source:
            raise ValueError('Source identity required')
        if isinstance(clock, bool) or not isinstance(clock, (float, int)) or not math.isfinite(clock) or clock < 0:
            raise ValueError('Finite nonnegative evidence time required')
        if self.source not in (None, source):
            raise ValueError('Create a separate session for another recording')
        if clock <= self.clock:
            raise ValueError('Strictly increasing review clocks required')
        knee = review.get('knee_range', {})
        emitted = review.get('evidence_plan', {}).get('numeric_emitted_at_seconds')
        ready = knee.get('measurement_status') == 'ready'
        if ready and (isinstance(emitted, bool) or not isinstance(emitted, (float, int))
                      or not math.isfinite(emitted) or emitted < 0 or emitted > clock):
            raise ValueError('Ready reviews require a past/current numeric emission')
        if ready and self.last_rep is not None and emitted < self.last_rep:
            raise ValueError('Numeric emissions must advance')
        self.source = source
        self.clock = clock
        is_new = ready and emitted != self.last_rep
        active = review.get('status') != 'no_squat_coaching'
        selected = []
        if not active or not ready:
            self.streaks = {}
        elif is_new:
            self.last_rep = emitted
            self.measured_reps += 1
            # General instruction and reinforcement never count as corrections.
            candidates = [c for c in review.get('action_candidates', []) if c['kind'] in CORRECTION_KINDS]
            current = {c['action_id'] for c in candidates}
            self.streaks = {code: self.streaks.get(code, 0) + 1 for code in current}
            eligible = [c for c in candidates if self.streaks[c['action_id']] >= self.confirmations
                        and clock >= self.busy_until
                        and clock - self.spoken_at.get(c['action_id'], -math.inf) >= self.reminder_seconds]
            eligible.sort(key=lambda c: -c['priority'])
            # One specific next-rep correction leaves room for rep-count audio.
            selected = eligible[:1]
            for cue in selected:
                self.spoken_at[cue['action_id']] = clock
                # Export speech uses175wpm; reserve a half-second margin.
                # Real playback must replace this estimate with completion events.
                self.busy_until = clock + len(cue['text'].split()) * 60 / 175 + .5
        return {'source_video_sha256': source, 'available_at_seconds': clock,
                'measured_complete_cycles': self.measured_reps, 'new_measured_cycle': is_new and active,
                'pt_cues': selected, 'narration': ' '.join(c['text'] for c in selected),
                'candidate_streaks': dict(self.streaks),
                'estimated_speech_busy_until_seconds': self.busy_until,
                'status': 'specific_correction' if selected else 'no_confirmed_new_correction',
                'limits': 'Offline causal review arbitration. Measured cycles are not validated rep/set totals; no wall-clock streaming or correction-accuracy claim.'}
