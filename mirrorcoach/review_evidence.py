"""Verified joins and emission-time frame plans for offline component reviews."""
import bisect
import hashlib
import json
import math
from pathlib import Path


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def load_verified_pair(numeric_path, trace_path):
    numeric = json.loads(Path(numeric_path).read_text())
    trace_bytes = Path(trace_path).read_bytes()
    trace = json.loads(trace_bytes)
    if numeric.get('component_report_sha256') != hashlib.sha256(trace_bytes).hexdigest():
        raise ValueError('Numeric report requires its exact component trace hash')
    if numeric.get('video_sha256') != trace.get('video_sha256'):
        raise ValueError('Numeric/trace source mismatch')
    if not isinstance(numeric.get('cycles'), list) or not isinstance(trace.get('records'), list):
        raise ValueError('Standalone numeric report and component trace required')
    return numeric, trace


def plan_evidence(numeric, trace, frame_times):
    if numeric['video_sha256'] != trace['video_sha256']:
        raise ValueError('Numeric/trace source mismatch')
    if not frame_times or any(not finite_number(t) or t < 0 for t in frame_times):
        raise ValueError('Finite nonnegative frame clocks required')
    if any(a >= b for a, b in zip(frame_times, frame_times[1:])):
        raise ValueError('Strictly increasing frame clocks required')
    records = {}
    for record in trace['records']:
        if not record.get('fully_bounded_cycle'):
            continue
        emission = record['generated_at']
        if not finite_number(emission) or emission in records:
            raise ValueError('Distinct finite component emissions required')
        records[emission] = record
    plans = []; rejected = []
    for index, cycle in enumerate(numeric['cycles']):
        measurement = cycle.get('measurement')
        if measurement is None:
            rejected.append({'cycle_index':index, 'reason':'unmeasured_cycle'}); continue
        emission = cycle['generated_at']
        if emission not in records:
            raise ValueError('Measured cycle missing from matching component trace')
        marks = records[emission]['refined_boundaries']
        ordered = [marks[k] for k in ('descent_start','bottom_reached','ascent_start','standing_reached')]
        if any(not finite_number(t) or t < 0 for t in ordered) or any(a > b for a,b in zip(ordered,ordered[1:])):
            raise ValueError('Ordered finite movement endpoints required')
        if measurement['standing_reached'] != marks['standing_reached'] or measurement['generated_at'] != emission or emission < ordered[-1]:
            raise ValueError('Measurement/trace endpoint mismatch')
        targets = [marks['descent_start'], marks['bottom_reached'], emission]
        indices = [bisect.bisect_left(frame_times,t) for t in targets]
        if indices[-1] >= len(frame_times):
            rejected.append({'cycle_index':index, 'reason':'emission_beyond_available_frames'}); continue
        selected = [frame_times[i] for i in indices]
        if selected[-1] - marks['standing_reached'] > .75:
            rejected.append({'cycle_index':index, 'reason':'stale_at_first_available_frame'}); continue
        if not indices[0] < indices[1] < indices[2]:
            rejected.append({'cycle_index':index, 'reason':'insufficient_distinct_support_frames'}); continue
        plans.append({'cycle_index':index,'frame_indices':indices,'times':selected,
                      'frame_roles':['descent_support','bottom_support','result_available'],
                      'available_at_seconds':selected[-1],'numeric_emitted_at_seconds':emission,
                      'actual_standing_reached_seconds':marks['standing_reached'],
                      'movement_boundaries':dict(marks),'source_video_sha256':numeric['video_sha256']})
    return {'plans':plans,'rejected':rejected,
            'limits':'Offline evidence assembly; result-available frame is not a relabelled standing event. No capture-to-speech latency claim.'}


def select_numeric_measurement(cycles, clock):
    """Use only emitted results; future report presence never changes the status."""
    if not finite_number(clock) or clock < 0:
        raise ValueError('Finite nonnegative evidence clock required')
    emitted = [c for c in cycles if finite_number(c.get('generated_at')) and 0 <= c['generated_at'] <= clock + 1e-9]
    if not emitted:
        return None, 'awaiting_measurement'
    eligible = []; reasons = []
    for cycle in emitted:
        measurement = cycle.get('measurement')
        if not measurement:
            reasons.append('unmeasured_cycle'); continue
        end = measurement.get('standing_reached')
        generated = measurement.get('generated_at', cycle['generated_at'])
        features = measurement.get('features_degrees', {})
        if (not finite_number(end) or end < 0 or end > cycle['generated_at']
                or not finite_number(generated) or generated < end or generated > cycle['generated_at']
                or any(not finite_number(features.get(k)) for k in ('left_knee_bend','right_knee_bend'))):
            reasons.append('invalid_measurement'); continue
        if clock - end > .75:
            reasons.append('stale_measurement'); continue
        eligible.append(cycle)
    if eligible:
        return max(eligible,key=lambda c:c['generated_at']), 'ready'
    return None, 'invalid_measurement' if 'invalid_measurement' in reasons else 'stale_measurement' if 'stale_measurement' in reasons else 'unmeasured_cycle'


def foot_source_coverage(frames):
    """A necessary source-boundary check, never proof of visibility or contact."""
    if not frames:raise ValueError('Source landmark frames required')
    unsupported=[]
    for index,points in enumerate(frames):
        for landmark in range(27,33):
            p=points[landmark] if len(points)>landmark else []
            if len(p)!=4 or any(not finite_number(p[k]) for k in (0,1,3)) or p[3]<.2:
                reason='unsupported_anchor'
            elif not (0<=p[0]<1 and 0<=p[1]<1):reason='outside_source_frame'
            else:continue
            unsupported.append({'support_frame':index+1,'landmark_index':landmark,'reason':reason})
    return {'foot_anchors_supported':not unsupported,'unsupported':unsupported,
            'limits':'In-frame pose anchors are only a necessary coverage check, not proof of complete visible soles, force/pressure or contact. Confidence cannot override source boundaries.'}
