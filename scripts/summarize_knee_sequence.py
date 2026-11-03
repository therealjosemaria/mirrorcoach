"""Summarize four sparse fixed-leg samples without inventing event timing."""
import math


def summarize_samples(rows):
    if len(rows) != 4:
        raise ValueError('Exactly four predefined samples required')
    times = [row['source_pts_seconds'] for row in rows]
    angles = [row['projected_internal_angle_degrees'] for row in rows]
    if not all(math.isfinite(t) for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Finite strictly increasing source times required')
    if any(a is None or not math.isfinite(a) for a in angles):
        raise ValueError('Every sample needs a finite measured angle')
    if any(row['minimum_visibility'] < .6 or not math.isfinite(row['minimum_visibility']) for row in rows):
        raise ValueError('Every sample needs sufficient visibility')
    return dict(
        sampled_bend_unbend_pattern_supported=max(angles[1:3]) < min(angles[0], angles[3]),
        source_times_seconds=times,
        projected_angles_degrees=angles,
        sampling_gaps_seconds=[b-a for a, b in zip(times, times[1:])],
        observation_span_seconds=times[-1]-times[0],
        descent_duration_seconds=None,
        ascent_duration_seconds=None,
        bottom_dwell_seconds=None,
        precise_tempo_measured=False,
        continuous_tracking_tested=False,
        limits='Sparse independent still observations; timestamps describe sampling, not motion events or full repetition duration.',
    )
