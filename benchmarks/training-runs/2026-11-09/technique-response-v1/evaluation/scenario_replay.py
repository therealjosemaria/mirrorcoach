"""Controlled numeric response sequences, not visual/trainee validation."""
import json
from pathlib import Path
from mirrorcoach.stance_response import assess as stance
from mirrorcoach.hip_response import assess as hips
from mirrorcoach.torso_response import assess as torso
from mirrorcoach.technique_session import TechniqueSession, LiveCueQueue

OUT=Path(__file__).resolve().parent
# Freeze desired behaviours before scoring the generated timeline.
EXPECTED={
 'stance': {'needs_adjustment','improving_still_outside','corrected','reminder','recurred','overcorrected'},
 'hips': {'needs_adjustment','improving_still_outside','corrected','reminder','recurred'},
 'torso': {'needs_adjustment','improving_still_outside','corrected','reminder','recurred','overcorrected_unsupported_direction'},
}
VALUES={'stance':[.6,.72,.72,.72,.72,1.,1.,.6,1.4,1.],
        'hips':[-20,-12,-12,-12,-12,8,8,-20,8,8],
        'torso':[50,42,42,42,42,27,27,50,15,27]}
TIMES=[0,5,10,18,31,36,40,45,50,55]

def adapter(component,value,identity):
    if component=='stance':
        return stance(value,reference_id='controlled-selected-width',evidence_id=identity,placement_confirmed=True)
    if component=='hips':
        def obs(hip,knee):return dict(observable=True,hip_relative_ankle_x_pixels=hip,knee_internal_degrees=knee)
        return hips(obs(0,170),obs(value,120),facing='image_left',phase='lowering',
                    context_compatible=True,reference_id='controlled-comparable-lowering-window',evidence_id=identity)
    ref=dict(id='controlled-compatible-torso',exercise='bodyweight_squat',view_context='near-side',
             position_context='low-squat',minimum_degrees=23.5,target_degrees=27.,maximum_degrees=30.6)
    return torso(value,ref,evidence_id=identity,view_context='near-side',position_context='low-squat')

def run(component):
    s=TechniqueSession();q=LiveCueQueue();trace=[];played=[];all_states=set()
    for attempt,(t,v) in enumerate(zip(TIMES,VALUES[component])):
        for delta in (0,.2):
            now=t+delta
            a=adapter(component,v,f'{component}-{now}')
            p=s.observe(now,context_id=component+'-controlled',attempt_id=str(attempt),assessments=[a])
            if p['invalidate_all']:q.invalidate(reason='context')
            for c in p['invalidate_components']:q.invalidate(component=c,reason='evidence_changed')
            for e in p['events']:q.offer(e,duration_seconds=2.)
            event=q.poll(now,context_id=p['context_id'])
            if event:
                assert s.acknowledge(event['id'],started_at=event['start'])
                played.append(event)
            all_states.update(x['state'] for x in p['states'].values())
            trace.append(dict(time=now,value=v,packet=p))
    assert EXPECTED[component] <= all_states,(component,EXPECTED[component]-all_states)
    for first,second in zip(played,played[1:]):assert second['start']>=first['end']+q.pause
    # Explicit supplied interruptions; no pretend walking/lying classifier.
    for i,activity in enumerate(('missing','paused','off_task','active')):
        p=s.observe(60+i,context_id=component+'-controlled',activity=activity)
        if p['invalidate_all']:q.invalidate(reason=activity)
        assert q.poll(60+i,context_id=p['context_id'],active=p['coaching_status']=='active') is None
        trace.append(dict(time=60+i,packet=p,activity_label_origin='controlled caller input'))
    assert p['coaching_status']=='new_context_required'
    return dict(evidence_type='synthetic numeric scenarios, not video validation',component=component,
                expected_states=sorted(EXPECTED[component]),observed_states=sorted(all_states),
                duration_origin='estimated 2 seconds per cue; no audio synthesis or latency claim',
                spoken_timeline=played,trace=trace,discarded=q.discarded)

def main():
    freeze=dict(expected={k:sorted(v) for k,v in EXPECTED.items()},times=TIMES,values=VALUES,
                labels='Controlled numeric inputs; unchanged expected behaviour after bug repairs.')
    path=OUT/'SCENARIO_FREEZE.json'
    if path.exists():assert json.loads(path.read_text())==freeze
    else:path.write_text(json.dumps(freeze,indent=2)+'\n')
    result={'cases':[run(c) for c in EXPECTED],'new_pose_calls':0,'training_or_fits':0}
    (OUT/'SCENARIO_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({r['component']:[{'time':e['start'],'state':e['response_state'],'text':e['message']} for e in r['spoken_timeline']] for r in result['cases']},indent=2))
if __name__=='__main__':main()
