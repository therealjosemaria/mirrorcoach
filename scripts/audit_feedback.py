"""Audit offline feedback proposals; source activity is evaluation truth only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.feedback import FeedbackPlanner


def audit(report,source_activity):
    unverified=FeedbackPlanner();oracle=FeedbackPlanner();ungated=FeedbackPlanner()
    proposals=[]
    for record in report['records']:
        t=record['generated_at']
        proposals.append({'cycle_generated_at':t,
                          'runtime_without_activity_verification':unverified.plan(record,now=t),
                          'oracle_activity_condition_NOT_runtime':oracle.plan(record,now=t,activity_confirmed=source_activity=='squats'),
                          'unguarded_session_assumes_squats':ungated.plan(record,now=t,activity_confirmed=True)})
    completed=sum(bool(r['fully_bounded_cycle']) for r in report['records'])
    return {'source_activity_evaluation_only':source_activity,'fully_bounded_motion_cycles':completed,
            'raw_squatlike_cycles_on_other_activity':completed if source_activity!='squats' else 0,
            'runtime_spoken_message_count':sum(p['runtime_without_activity_verification']['spoken_text'] is not None for p in proposals),
            'tempo_messages_with_oracle_activity':sum(p['oracle_activity_condition_NOT_runtime']['spoken_text'] is not None for p in proposals),
            'unguarded_messages_on_other_activity':sum(p['unguarded_session_assumes_squats']['spoken_text'] is not None for p in proposals) if source_activity!='squats' else 0,
            'actionable_posture_corrections':sum(p['runtime_without_activity_verification']['posture_correction'] is not None for p in proposals),
            'posture_feedback_usefulness':'Not demonstrated: no validated posture-to-correction mapping; abstention is not coaching success.',
            'tempo_feedback_usefulness':'Factual inferred durations can be reported with independent activity confirmation; numerical faithfulness is not independently reviewed timing accuracy or user usefulness.',
            'feedback':proposals,'limits':'Source activity labels used only for evaluation/counterfactual oracle, never model inference. No independent technique/cue labels for this fresh footage. Zero emitted corrections cannot establish sensitivity or guidance efficacy.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--components',type=Path,required=True);parser.add_argument('--source-activity',choices=('squats','pushups'),required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    components=json.loads(args.components.read_text());result=audit(components,args.source_activity)
    result.update(title=components['title'],video_sha256=components['video_sha256'],component_report_sha256=hashlib.sha256(args.components.read_bytes()).hexdigest(),
                  planner_sha256=hashlib.sha256((Path(__file__).resolve().parents[1]/'mirrorcoach/feedback.py').read_bytes()).hexdigest())
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='feedback'},indent=2))


if __name__=='__main__':main()
