"""Reproduce the authorized sampled-frame review through installed AGY ACP.

Images remain local/private. Only final agent text is retained, never thoughts.
"""
import base64,json,queue,subprocess,threading,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]

def main():
    scenarios=json.loads((HERE.parent/'evaluation/SCENARIO_RESULTS.json').read_text())
    actual=json.loads((HERE.parent/'integration/ACTUAL_REPLAY.json').read_text())
    timelines={c['component']:[{k:e[k] for k in ('start','message','response_state')} for e in c['spoken_timeline']] for c in scenarios['cases']}
    real=[]
    for session in actual['sessions']:
        for row in session['trace']:
            if row.get('queue_start'):
                e=row['queue_start'];real.append(dict(source=session['session_name'],time=e['start'],text=e['message']))
    prompt='''Final round2 Mirror PT coaching review. No tools/commands/file reads/edits. English only. You can see attached PNG sheets but CANNOT hear audio or see continuous video. First describe clothing/scenes/positions to verify actual image access. Two different demonstrators/sources: Healthfx sparse anchors (not continuous motion); PureGym contact sheet has repeated SAME squat at1/2/4fps for sampling comparison. Labels on PureGym are cached knee-slope proxy labels, NOT human truth. Independently inspect visible positions; do not just repeat labels.
Known bodyweight squat context and person/view are supplied; not autonomous activity recognition. MediaPipe Pose Full landmarks were cached, geometry unchanged; fitted torso bank6950ba79 unchanged; own Healthfx family excluded. No new pose/refit/neural training. Stance stays confirmed through ankle jitter unless clear placement evidence. Torso is inclination NOT spinal rounding. Accepted reference pattern is NOT universal correctness. Hip initiation/lowering guidance is movehipsbackwithkneebend, no calibrated upper or reversecue. Torso above compatible region supports chestlift; below has no sourced reversecue. Missing/offtask contexts supplied; floor/walking NOT detected from missing landmarks. Queue cancels stale context, no overlap, actual playbackack required; durations below estimated, NO new audio was produced.
Round1 critique adopted: distinct action-preserving reminder variants, shorter progress and recurrence, drop vague less-prefix from stanceovershoot. We rejected invented "chest dropped"/"hips drifted forward" diagnoses without that evidence, narrow universalwidth claim, arbitrary7-wordhardcap, strictphasespeechrequirement. Feedback within ongoing exercise is allowed; earlyspecificbetter but notmustlandonephase. Sourcepractices RoyalNavy/Healthfx/Washington/Emily, paraphrases not directquotes. Gemini edits do NOT become posture groundtruth or new reference measurements.
Review two categories separately: REAL CACHE replay timeline with sparse images (supported/unclear, specifictext), and CONTROLLED NUMERIC trajectories (not video validation) for coherent instruction direction/progress/unchanged/overshoot/recurrence. Repetition variation cannot substitute for better detection. No generalaccuracy/clinical/livevalidityclaim. If initialstance49/50 vs54 looks different, assess qualitatively only, no numeric band validation from thumbnails. PureGym firsthipcue4.2 can refer to movinghipsback in lowering; don't require instantcompletedrep. The stancecorrection followedbyaffirmation is prerecorded demonstrator, NOT proof theyheard/responded. Frame density study:1fpsmissedcachedpause,2allphasesup.4sdelay,4allup.16s; not human truth/general guarantee. Assess practical2fpsoverview/4ambiguouswindow proposal, not claim exactmeasurements fromimages.
Return conciseJSON: visual_access_evidence, real_cue_review, revised_language_review, sampling_review, critical_findings, keep, limits, ready_for_controlled_demo_vs_remaining_gaps. Distinguish directlyseen/contextsupplied/style/synthetic. No unsupporteddirectionorreachbeyond evidence.\nREAL TIMELINE:\n'''+json.dumps(real)+'\nCONTROLLED TRAJECTORIES:\n'+json.dumps(timelines)
    (HERE/'VISUAL_PROMPT.txt').write_text(prompt)
    images=[Path('/private/tmp/mirrorpt-technique-response-sampling/healthfx-context-anchors.png'),Path('/private/tmp/mirrorpt-technique-response-sampling/puregym-review-1-2-4fps.png')]
    ledger=json.loads((HERE/'CALL_LEDGER.json').read_text());assert len(ledger['calls'])<ledger['maximum_calls']
    entry=dict(number=len(ledger['calls'])+1,kind='sampled_frames_and_revised_text',round=2,model='gemini-3.8-flash-high',status='started')
    ledger['calls'].append(entry);(HERE/'CALL_LEDGER.json').write_text(json.dumps(ledger,indent=2)+'\n')
    err=Path('/private/tmp/mirrorpt-technique-review-acp.log').open('w')
    p=subprocess.Popen(['/Users/josemosciaro/.local/bin/agy','acp','--sandbox'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,text=True,bufsize=1)
    q=queue.Queue();chunks=[]
    def read():
        for line in p.stdout:
            try:q.put(json.loads(line))
            except ValueError:pass
    threading.Thread(target=read,daemon=True).start()
    def call(i,method,params,timeout=35):
        p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=i,method=method,params=params))+'\n');p.stdin.flush()
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try:d=q.get(timeout=1)
            except queue.Empty:continue
            if d.get('method')=='session/update':
                u=d.get('params',{}).get('update',{})
                if u.get('sessionUpdate')=='agent_message_chunk':chunks.append(u.get('content',{}).get('text',''))
            if d.get('method')=='session/request_permission':
                p.stdin.write(json.dumps({'jsonrpc':'2.0','id':d['id'],'result':{'outcome':{'outcome':'cancelled'}}})+'\n');p.stdin.flush()
            if d.get('id')==i and ('result' in d or 'error' in d):return d
        raise TimeoutError(method)
    try:
        init=call(1,'initialize',dict(protocolVersion=1,clientCapabilities={},clientInfo=dict(name='mirrorpt-response-review',version='0.1')))
        session=call(2,'session/new',dict(cwd='/private/tmp/mirrorpt-agy-review',mcpServers=[]))['result']
        assert session['models']['currentModelId']=='gemini-3.8-flash-high'
        result=call(3,'session/prompt',dict(sessionId=session['sessionId'],prompt=[dict(type='text',text=prompt),*[dict(type='image',mimeType='image/png',data=base64.b64encode(x.read_bytes()).decode()) for x in images]]),120)
        receipt=dict(model=session['models']['currentModelId'],capabilities=init['result']['agentCapabilities']['promptCapabilities'],result=result,response=''.join(chunks),review_type='sampled image + text, no direct audio/video')
        (HERE/'GEMINI_VISUAL_2.json').write_text(json.dumps(receipt,indent=2)+'\n')
        entry['status']='completed' if 'error' not in result else 'error'
        print(receipt['response'])
    finally:
        (HERE/'CALL_LEDGER.json').write_text(json.dumps(ledger,indent=2)+'\n')
        p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
        err.close()
if __name__=='__main__':main()
