"""Finish authorized speech/media delivery from frozen measurements; no inference."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from mirrorcoach.coaching_queue import schedule


ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[3]
PRIVATE=REPO/'benchmarks/private/four-component-measurement-v2'
PARENT=ROOT.parent/'four-component-set-replay-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height','-of','json',str(path)],text=True))


def write(name,value):
    with (ROOT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def prepare():
    c=json.loads((ROOT/'CONTRACT.json').read_text())
    early=json.loads((ROOT/'front-1470-EARLY.json').read_text());assert early['passed']
    samples=json.loads((ROOT/'MEASUREMENTS.json').read_text())['samples']
    run=[];affirm=None
    for row in samples:
        if row['view']!='front' or not row['dense_rate_sample'] or row['source_pts_seconds']<52:continue
        if row['stance']['eligible'] and row['stance']['match']:
            if run and abs(row['source_pts_seconds']-run[-1]['source_pts_seconds']-.2)>1e-6:run=[]
            run.append(row)
            if len(run)==3:affirm=row;break
        else:run=[]
    if affirm is None:raise ValueError('No stable observed stance match;do not invent affirmation')
    text=PRIVATE/'stance-correction.txt';voice=PRIVATE/'stance-correction-native.aiff'
    with text.open('x') as f:f.write(early['prediction']['message']+'\n')
    subprocess.run(['say','-v','Samantha','-r','185','-f',str(text),'-o',str(voice)],check=True)
    duration=float(probe(voice)['format'].get('duration',0));assert .1<duration<12
    old_audio=json.loads((PARENT/'AUDIO_INPUTS.json').read_text())['audio']
    audio_by_component={r['component']:r for r in old_audio}
    for row in old_audio:assert sha(row['path'])==row['sha256']
    old_rows=json.loads((PARENT/'RAW_DECISIONS.json').read_text())['rows']
    old_by_component={row['component']:row for row in old_rows}
    events=[dict(id='real-stance-correction',component='stance',outcome='adjustment',message=early['prediction']['message'],evidence_time=49.,duration_seconds=duration,valid_until=52.)]
    paths={'real-stance-correction':str(voice)}
    for component,source_time in [('stance',affirm['source_pts_seconds']),('feet',55.2),('hips',65.666667),('torso',67.3)]:
        row=old_by_component[component];a=audio_by_component[component]
        assert a['text']==row['prediction']['message']
        identity=component+'-affirmation'
        events.append(dict(id=identity,component=component,outcome='affirmation',message=a['text'],evidence_time=source_time,duration_seconds=a['duration_seconds'],valid_until=63.3 if component in ('stance','feet') else 72.8))
        paths[identity]=a['path']
    plan=schedule(events,49.,72.8,pause_seconds=1.6,max_age_seconds=12.)
    assert len(plan['scheduled'])==5 and not plan['discarded']
    assert plan['scheduled'][0]['outcome']=='adjustment'
    assert all(b['start']>=a['end']+1.6-1e-9 for a,b in zip(plan['scheduled'],plan['scheduled'][1:]))
    write('SCHEDULE.json',plan)
    write('AUDIO_PLAN.json',dict(voice='Samantha',language='English',words_per_minute=185,paths=paths,correction_sha256=sha(voice),stable_stance_evidence_times=[r['source_pts_seconds'] for r in run],source_of_other_affirmations='Originalv1checkedmoments;notblanketacceptanceofeverydenseframe.',new_pose_calls=0))
    print(json.dumps([dict(id=v['id'],message=v['message'],start=v['start'],end=v['end']) for v in plan['scheduled']]),flush=True)


def mux():
    plan=json.loads((ROOT/'SCHEDULE.json').read_text());audio=json.loads((ROOT/'AUDIO_PLAN.json').read_text())
    silent=PRIVATE/'healthfx-mathematical-overlay-silent.mp4';output=PRIVATE/'healthfx-math-reference-coaching.mp4';mp3=PRIVATE/'healthfx-math-reference-coaching.mp3'
    command=['ffmpeg','-nostdin','-v','error','-n','-i',str(silent),'-f','lavfi','-t','23.8','-i','anullsrc=r=44100:cl=mono']
    filters=[];mix=['[1:a]']
    for index,event in enumerate(plan['scheduled'],2):
        command+=['-i',audio['paths'][event['id']]]
        delay=round((event['start']-49)*1000)
        filters.append(f'[{index}:a]asetpts=PTS-STARTPTS,adelay={delay}[cue{index}]');mix.append(f'[cue{index}]')
    filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    command+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','96k','-t','23.8','-movflags','+faststart',str(output)]
    subprocess.run(command,check=True)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(output),'-vn','-c:a','libmp3lame','-q:a','3',str(mp3)],check=True)
    vp=probe(output);ap=probe(mp3)
    assert abs(float(vp['format']['duration'])-23.8)<.1 and abs(float(ap['format']['duration'])-23.8)<.1
    assert {s['codec_type'] for s in vp['streams']}=={'video','audio'}
    volume=subprocess.run(['ffmpeg','-hide_banner','-i',str(mp3),'-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True).stderr
    assert 'mean_volume:' in volume and 'mean_volume: -inf' not in volume
    write('MEDIA_VERIFICATION.json',dict(video=dict(path=str(output),sha256=sha(output),bytes=output.stat().st_size,probe=vp),audio=dict(path=str(mp3),sha256=sha(mp3),bytes=mp3.stat().st_size,probe=ap),spoken_corrections=1,spoken_affirmations=4,overlap=False,volume=[s.strip() for s in volume.splitlines() if 'volume:' in s],new_pose_calls=0))
    print(json.dumps(dict(video=str(output),audio=str(mp3),five_nonoverlapping_cues=True)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',choices=['prepare','mux'],required=True)
    prepare() if p.parse_args().stage=='prepare' else mux()
