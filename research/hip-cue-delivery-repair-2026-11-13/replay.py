"""Replay the same cached Washington inputs and measured delays, without models."""
import json,sys,bisect,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];BASE=ROOT/'research/complete-coaching-transfer-2026-11-13'
sys.path[:0]=[str(ROOT),str(HERE)]
from delivery import RecentHipCoach
def read(p):return json.loads(Path(p).read_text())
def save(name,data):
    with (HERE/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def main():
    contract=read(HERE/'CONTRACT.json')
    for name,h in contract['inputs'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h
    audio=read(ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13/michael-audio/MANIFEST.json')
    coach=RecentHipCoach({r['message']:r['duration_seconds'] for r in audio['phrases']})
    previous=read(BASE/'COACH_REPLAY.json');poses=read(BASE/'POSE_ARRIVALS.json');times=[p['available_at'] for p in poses]
    fps=read(BASE/'POSE_INPUTS.json')['fps'];trace=read(BASE/'TIMELINE.json');by_time={r['time']:r for r in trace}
    for row in previous['trace']:
        t=row['time'];i=bisect.bisect_right(times,t)-1;pose=poses[i] if i>=0 else None
        context=row['packet']['context_id'];current=by_time[t]
        valid=pose is not None and pose['view']==current['view'] and current['view']=='side'
        coach.observe(t,context=context,activity=row['activity'],assessments=row['input_assessments'],stage=row['stage'],
            attempt='known_squat_exercise',current_pose_time=None if pose is None else pose['native_index']/fps,
            current_pose_available_at=None if pose is None else pose['available_at'],
            hip_observable=bool(valid and pose['geometry'].get('hip_measurement',{}).get('observable')))
    result=coach.result();end=read(BASE/'CONTRACT.json')['source']['window'][1]
    for c in result['queue_starts']:c['effective_end']=min(c['effective_end'],end)
    original=[(c['component'],c['message'],c['start'],c['effective_end']) for c in previous['queue_starts']]
    kept=[(c['component'],c['message'],c['start'],c['effective_end']) for c in result['queue_starts'] if c['component']!='hips']
    assert original==kept,'Existing stance/torso delivery changed'
    hips=[c for c in result['queue_starts'] if c['component']=='hips'];assert len(hips)==1 and hips[0]['outcome']=='affirmation'
    cue=hips[0];assert 1.<cue['start']-cue['evidence']['native_time']<=6.
    original_hip=next(e for row in previous['trace'] for e in row['packet']['events'] if e['component']=='hips')
    assert cue['id']==original_hip['id'] and cue['evidence']==original_hip['evidence']
    pause=read(BASE/'CONTRACT.json')['source']['reviewed_activity']['standing_turn_pause']
    assert all(max(0.,min(c['effective_end'],pause[1])-max(c['start'],pause[0]))==0. for c in result['queue_starts'])
    for c in result['queue_starts']:
        current=by_time[c['start']];assert current['activity']=='active' or c['component']=='stance' and current['stage']=='setup'
        assert c['start']-c['evidence']['native_time']<=(6. if c['component']=='hips' else 1.)
    summary=dict(passed=True,new_spoken_hip=dict(message=cue['message'],source_start=cue['start'],clip_start=cue['start']-27.,
        source_end=cue['effective_end'],native_evidence_time=cue['evidence']['native_time'],age_at_playback=cue['start']-cue['evidence']['native_time'],
        evidence_value_pixels=cue['evidence']['value'],evidence_id_unchanged=True),existing_stance_and_torso_exactly_preserved=True,
        reviewed_pause_speech_overlap_seconds=0.,retention_substitutions=sum(r['decision']['retained'] for r in coach.retention_trace),
        new_model_calls=0,new_pose_calls=0,new_audio_model_calls=0,training_steps=0,reference_refits=0,
        delay_replay='Same previous measured-cost timeline; no new live-latency claim.')
    save('COACH_REPLAY.json',result);save('RETENTION_TRACE.json',coach.retention_trace);save('SUMMARY.json',summary)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
