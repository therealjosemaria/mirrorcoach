"""Score a frozen new-recording batch without turning model prose into truth."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from mirrorcoach.actionable_coach import actionable_review
from mirrorcoach.coaching_session import CoachingSession, CORRECTION_KINDS
from mirrorcoach.drill_decision import DrillDecisionSession
from mirrorcoach.contextual_coach import compile_contextual_review
from mirrorcoach.review_evidence import load_verified_pair


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compile_one(numeric, visual, job, target, profile):
    """Reject schema errors; no silent enum rewriting or guessed instructions."""
    visual = dict(visual, source_foot_coverage=job['source_foot_coverage'])
    result = compile_contextual_review(numeric, visual, reference_context=job['context'], tempo_target=target)
    result.update(evidence_plan=job['evidence_plan'], sheet_sha256=visual['sheet_sha256'],
                  label=job['label'], source_foot_coverage=job['source_foot_coverage'])
    return actionable_review(result, profile)


def evaluate_decision_events(evidence, drill=None):
    """Opt-in timing evidence mode; same runner, no legacy anatomical cue path."""
    sessions={};events=[]
    for item in sorted(evidence['events'],key=lambda e:(e['source_video_sha256'],e['last_input_seconds'])):
        session=sessions.setdefault(item['source_video_sha256'],DrillDecisionSession(drill))
        events.append(session.update(item))
    spoken=[e for e in events if e['session']['pt_cues']]
    return {'events':events,'summary':{'input_cycles':len(events),'recordings':len(sessions),
            'selected_drill':drill['id'] if drill else None,'spoken_action_events':len(spoken),
            'action_ids':dict(Counter(c['action_id'] for e in spoken for c in e['session']['pt_cues'])),
            'decision_reasons':dict(Counter(e['decision_reason'] for e in events)),
            'anatomical_corrective_accuracy':None,'user_intent_is_benchmark_scenario':bool(drill and drill.get('benchmark_scenario'))},
            'scope':'Explicit selected-drill timing mechanics on development data; no learned-coach accuracy claim.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('assembly', 'visual-reviews', 'tempo-target', 'tempo-profile'):
        p.add_argument('--' + key, type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--decision-evidence',type=Path)
    p.add_argument('--selected-drill',type=Path)
    a = p.parse_args()
    if a.decision_evidence:
        if any((a.assembly,a.visual_reviews,a.tempo_target,a.tempo_profile)):
            p.error('Decision-evidence and legacy visual-review modes are separate inputs')
        if a.output.exists():raise FileExistsError('Preserve prior decision output')
        evidence=json.loads(a.decision_evidence.read_text())
        drill=json.loads(a.selected_drill.read_text()) if a.selected_drill else None
        result=evaluate_decision_events(evidence,drill)
        result.update(evidence_sha256=digest(a.decision_evidence),selected_drill_sha256=digest(a.selected_drill) if a.selected_drill else None)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result['summary'],indent=2));return
    if a.selected_drill or not all((a.assembly,a.visual_reviews,a.tempo_target,a.tempo_profile)):
        p.error('Legacy mode requires assembly, visual-reviews, tempo-target and tempo-profile')
    assembly = json.loads(a.assembly.read_text())
    target = json.loads(a.tempo_target.read_text()); profile = json.loads(a.tempo_profile.read_text())
    sessions = {}; events = []; rejected = []; states = Counter(); action_ids = Counter()
    baseline_corrections = 0
    for job in sorted(assembly['sources'], key=lambda j: (j['video'], j['evidence_plan']['available_at_seconds'])):
        numeric, _ = load_verified_pair(job['numeric'], job['trace'])
        if digest(job['numeric']) != job['numeric_report_sha256'] or digest(job['trace']) != job['component_trace_sha256']:
            raise ValueError('Changed numeric/trace identity')
        visual = json.loads((a.visual_reviews / (job['id'] + '.json')).read_text())
        plan = job['evidence_plan']
        if (digest(job['sheet']) != visual['sheet_sha256'] or visual['last_input_seconds'] != plan['available_at_seconds']
                or [f['source_frame_index'] for f in visual['frames']] != plan['frame_indices']):
            raise ValueError('Changed visual/frame identity')
        session = sessions.setdefault(job['video'], CoachingSession())
        try:
            review = compile_one(numeric, visual, job, target, profile)
        except (ValueError, KeyError, TypeError) as exc:
            rejected.append({'id': job['id'], 'reason': str(exc), 'source_video_sha256': numeric['video_sha256']})
            # An unusable intervening observation cannot confirm another rep.
            session.update({'source_video_sha256': numeric['video_sha256'], 'last_input_seconds': plan['available_at_seconds'],
                            'knee_range': {'measurement_status': 'unmeasured'}, 'action_candidates': []})
            events.append({'id': job['id'], 'source': job['video'], 'clock': plan['available_at_seconds'],
                           'status': 'rejected_observation', 'reason': str(exc), 'plan': plan})
            continue
        event = session.update(review)
        baseline_corrections += sum(c['kind'] in CORRECTION_KINDS for c in review['pt_cues'])
        states[review.get('knee_range', {}).get('state', 'not_assessed')] += 1
        action_ids.update(c['action_id'] for c in event['pt_cues'])
        events.append({'id': job['id'], 'source': job['video'], 'clock': plan['available_at_seconds'],
                       'status': 'compiled', 'baseline': review, 'session': event})
    result = {'events': events, 'rejected': rejected, 'summary': {
        'new_recordings': len(sessions), 'planned_repetitions': len(events),
        'compiled_repetitions': len(events) - len(rejected), 'rejected_observations': len(rejected),
        'baseline_corrective_cues': baseline_corrections, 'session_corrective_cues': sum(action_ids.values()),
        'session_action_ids': dict(action_ids), 'numeric_posture_states': dict(states),
        'independently_reviewed_correction_labels': 0, 'corrective_accuracy': None, 'product_accepted': False},
        'policy': {'confirmations': 2, 'reminder_seconds': 8, 'max_corrective_actions': 1},
        'limits': 'New recordings, not verified person-disjoint. No expert new-clip correction labels. Filtering fewer cues is not evidence of higher corrective accuracy. Sparse offline visual inference is not real-time throughput.'}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()
