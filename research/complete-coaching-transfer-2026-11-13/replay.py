"""Causal offline timing replay, with one waiting slot per independent worker."""
import json,sys,math,statistics,importlib.util
from copy import deepcopy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(HERE),str(ROOT/'research/activity-initial-start-repair-2026-11-13'),
             str(ROOT/'research/activity-coaching-replay-2026-11-12')]
from initial_start import InitialStartActivity
from gate import GatedCoach
from measurements import view_at,unavailable
from mirrorcoach.technique_session import LiveCueQueue

def latest_worker(rows,start=27.):
    """Measure service costs once, then simulate capture/arrival without backlog."""
    pending=list(deepcopy(rows));result=[];dropped=[];clock=start
    while pending:
        clock=max(clock,pending[0]['end'])
        ready=[r for r in pending if r['end']<=clock+1e-9]
        chosen=ready[-1];dropped.extend(r['end'] for r in ready[:-1]);pending=pending[len(ready):]
        result.append(dict(chosen,worker_start=clock,available_at=clock+chosen['processing_seconds']))
        clock=result[-1]['available_at']
    return result,dropped

def retained_regressions():
    prior=ROOT/'research/activity-descent-visibility-2026-11-13'
    spec=importlib.util.spec_from_file_location('retained_initial_replay',ROOT/'research/activity-initial-start-repair-2026-11-13/replay.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    raw=json.loads((prior/'COMBINED_RESPONSES.json').read_text());expected=json.loads((prior/'REPLAY.json').read_text())
    current=[]
    for prefix in ('T','F'):current+=module.run([r for r in raw if r['case_id'].startswith(prefix)])
    assert current==expected,'Prior decisions or timing changed'
    score=json.loads((prior/'SCORE.json').read_text());assert score['passed']
    return dict(exact_replay_preserved=True,tabata_original=score['results']['tabata']['original_panel'],
        tabata_full=score['results']['tabata']['full_video'],fittr_original=score['results']['fittr']['original_panel'],
        fittr_full=score['results']['fittr']['full_video'],new_calls=0)

def main():
    contract=json.loads((HERE/'CONTRACT.json').read_text());start,end=contract['source']['window'];fps=json.loads((HERE/'POSE_INPUTS.json').read_text())['fps']
    audio=json.loads((ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13/michael-audio/MANIFEST.json').read_text())
    durations={r['message']:r['duration_seconds'] for r in audio['phrases']}
    raw=[json.loads(s) for s in (HERE/'ACTIVITY.jsonl').read_text().splitlines()]
    acts,activity_dropped=latest_worker(raw,start);poses,pose_dropped=latest_worker(json.loads((HERE/'MEASUREMENTS.json').read_text()),start)
    history=InitialStartActivity();mapping={'A':'inactive','B':'active','C':'other','D':'unclear','invalid':'invalid'}
    for a in acts:
        a['state']=history.observe(mapping[a['prediction']],a['native_time']);a['age_at_arrival']=a['available_at']-a['native_time']
    coach=GatedCoach('setup_aware',durations);coach.queue=LiveCueQueue(pause_seconds=2.,maximum_age=1.)
    times=set(round(start+i/10,8) for i in range(math.floor((end-start)*10)+1))|{end}
    times|={a['available_at'] for a in acts if a['available_at']<=end};times|={p['available_at'] for p in poses if p['available_at']<=end}
    ai=pi=0;current_a=current_p=None;trace=[];ever_active=False
    for t in sorted(times):
        while ai<len(acts) and acts[ai]['available_at']<=t+1e-9:current_a=acts[ai];ai+=1
        while pi<len(poses) and poses[pi]['available_at']<=t+1e-9:current_p=poses[pi];pi+=1
        state='unknown' if current_a is None or t-current_a['native_time']>2.5 else current_a['state']
        if state=='active':ever_active=True
        stage='practice' if ever_active else 'setup'
        view=view_at(t);context='washington/woman/bodyweight_squat/'+view
        age=None if current_p is None else t-current_p['native_index']/fps
        eid='missing' if current_p is None else f"washington:{current_p['end']:.6f}"
        assessments=[unavailable(c,eid,'stale_or_incompatible_current_measurement') for c in ('stance','hips','torso')]
        if current_p and age<=1. and current_p['view']==view and view!='transition':
            assessments=deepcopy(current_p['assessments'])
            for r in assessments:r.update(native_time=current_p['native_index']/fps,pose_available_at=current_p['available_at'])
        for component,event in list(coach.queue.pending.items()):
            if t-event['evidence'].get('native_time',-math.inf)>1.:
                coach.queue.invalidate(component=component,reason='pose_evidence_more_than_1s_old')
        coach.observe(t,context=context,activity=state,assessments=assessments,stage=stage,attempt='known_squat_exercise')
        trace.append(dict(time=t,activity=state,activity_case=None if current_a is None else current_a['case_id'],
            activity_capture=None if current_a is None else current_a['native_time'],activity_available=None if current_a is None else current_a['available_at'],
            activity_processing=None if current_a is None else current_a['processing_seconds'],
            pose_end=None if current_p is None else current_p['end'],pose_age=age,view=view,stage=stage))
    result=coach.result()
    for cue in result['queue_starts']:
        cue['effective_end']=min(cue['effective_end'],end)
        assert cue['start']>=cue['evidence']['pose_available_at'] and cue['start']-cue['evidence']['native_time']<=1.+1e-8
        latest=next(r for r in reversed(trace) if r['time']<=cue['start']+1e-9)
        assert latest['activity']=='active' or latest['stage']=='setup' and latest['activity']=='inactive' and cue['component']=='stance'
        cue['activity_at_start']=latest
    # Independent video-review pause is evaluated, never used to control the coach.
    pause=contract['source']['reviewed_activity']['standing_turn_pause']
    overlaps=[dict(message=c['message'],seconds=max(0.,min(c['effective_end'],pause[1])-max(c['start'],pause[0]))) for c in result['queue_starts']]
    summary=dict(spoken_cues=[dict(message=c['message'],component=c['component'],source_start=c['start'],clip_start=c['start']-start,
        source_end=c['effective_end'],outcome=c['outcome'],evidence=c['evidence']) for c in result['queue_starts']],
        activity_timing=dict(processing_median=statistics.median(a['processing_seconds'] for a in raw),processing_max=max(a['processing_seconds'] for a in raw),
            arrival_age_median=statistics.median(a['age_at_arrival'] for a in acts),arrival_age_max=max(a['age_at_arrival'] for a in acts)),
        pose_timing=dict(processing_median=statistics.median(p['processing_seconds'] for p in poses),processing_max=max(p['processing_seconds'] for p in poses)),
        dropped_activity=activity_dropped,dropped_poses=pose_dropped,reviewed_pause=pause,reviewed_pause_speech_overlap=overlaps,
        stop_commands=result['stop_commands'],two_grounded_judgments=len(result['queue_starts'])>=2,
        offline_replay_of_measured_independent_worker_costs=True,simultaneous_end_to_end_hardware_latency_measured=False,
        supplied_context=contract['source']['provided_context'],training_steps=0,cloud_calls=0)
    for name,data in [('ACTIVITY_ARRIVALS.json',acts),('POSE_ARRIVALS.json',poses),('TIMELINE.json',trace),('COACH_REPLAY.json',result),('SUMMARY.json',summary),('RETENTION.json',retained_regressions())]:
        with (HERE/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='spoken_cues'},indent=2))
    for c in summary['spoken_cues']:print(round(c['clip_start'],3),c['message'],c['outcome'])
if __name__=='__main__':main()
