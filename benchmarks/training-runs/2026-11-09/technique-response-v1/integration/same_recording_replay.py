"""One chronological cached Healthfx replay through all three adapters."""
import hashlib,json
from pathlib import Path
from mirrorcoach.stance_response import assess as stance
from mirrorcoach.hip_response import assess as hips
from mirrorcoach.torso_response import assess_regions
from mirrorcoach.technique_session import TechniqueSession,LiveCueQueue

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[4]

def load(p):return json.loads(p.read_text())

def run():
    freeze=load(HERE/'SAME_RECORDING_FREEZE.json')
    input_paths=[ROOT/'benchmarks/training-runs/2026-11-04/four-component-measurement-v2/MEASUREMENTS.json',
                 BASE/'hips/DENSE_HEALTHFX_REPLAY.json',BASE/'torso/RETAINED_CONTEXT_REPLAY.json',BASE/'speech/SYNTHESIS.json']
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in input_paths}
    measurements={r['source_pts_seconds']:r for r in load(input_paths[0])['samples']}
    duration={r['text']:r['duration_seconds'] for r in load(input_paths[3])['phrases']}
    observations=[]
    for t in (49.,50.,54.,54.2,54.4,58.4,58.6,58.8):
        r=measurements[t]
        a=stance(r['stance']['relative_ratio'],reference_id='Healthfx-front55.2-selected-width',
                 evidence_id=r['id'],placement_confirmed=t<=54.4)
        observations.append((t,'Healthfx:front:setup','active',a))
    observations.append((62.8,'Healthfx:front:setup','paused',None))
    for r in load(input_paths[1])['observations']:
        a=hips(r['first'],r['second'],**r['adapter_kwargs'])
        observations.append((r['source_seconds'],'Healthfx:near-side:known-squat','active',a))
    for r in load(input_paths[2])['retained_cue_evidence']:
        old=r['response']
        ref=dict(id=old['reference_id'],exercise='bodyweight_squat',
                 view_context='healthfx_fixed_nearside_image_left',position_context='known_squat_compatible_reference_context',
                 accepted_intervals=old['accepted_intervals'])
        a=assess_regions(r['bank_prediction']['measured_degrees'],ref,evidence_id=old['evidence_id'],
                         view_context=ref['view_context'],position_context=ref['position_context'])
        observations.append((r['source_pts_seconds'],'Healthfx:near-side:known-squat','active',a))
    observations.append((73.,'Healthfx:near-side:known-squat','ended',None))
    s=TechniqueSession();q=LiveCueQueue();trace=[];starts=[]
    for t,context,activity,a in sorted(observations):
        packet=s.observe(t,context_id=context,activity=activity,attempt_id='known_squat_demonstration',assessments=[] if a is None else [a])
        if packet['invalidate_all']:q.invalidate(reason='supplied_context_change_or_review_window_end')
        for c in packet['invalidate_components']:q.invalidate(component=c,reason='changed_or_unavailable_evidence')
        for e in packet['events']:q.offer(e,duration_seconds=duration[e['message']])
        event=q.poll(t,context_id=context,active=packet['coaching_status']=='active')
        if event:
            assert s.acknowledge(event['id'],started_at=event['start'])
            starts.append(event)
        trace.append(dict(source_pts_seconds=t,input_assessment=a,packet=packet,queue_start=event))
    assert [e['message'] for e in starts]==freeze['expected_messages']
    assert [e['component'] for e in starts]==freeze['expected_components']
    assert [e['start'] for e in starts]==[50.,54.2,65.,67.6]
    assert all(b['start']>=a['end']+q.pause for a,b in zip(starts,starts[1:]))
    assert not q.pending
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in before.items())
    return dict(passed=True,source=freeze['source'],source_id=freeze['source_id'],new_pose_calls=0,training=0,refits=0,
                session_instances=1,queue_instances=1,three_components=True,trace=trace,queue_starts=starts,
                duration_origin='Actual offline Kokoro-82M Michael PCM durations; scheduling and acknowledgement simulated',
                audio_video_rendered=False,context_origin='supplied prior admitted person/view/phase/placement',
                input_hashes_preserved=before,limitations=freeze['limits'])

def main():
    result=run();assert run()==result
    (HERE/'SAME_RECORDING_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,cues=[dict(time=e['start'],text=e['message']) for e in result['queue_starts']],new_pose_calls=0)))
if __name__=='__main__':main()
