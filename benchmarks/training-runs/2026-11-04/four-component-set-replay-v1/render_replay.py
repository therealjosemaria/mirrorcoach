"""Render actual queued cues with local English speech on the real source clip."""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import textwrap

from mirrorcoach.coaching_queue import schedule


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height','-of','json',str(path)],text=True))


def srt_time(seconds):
    ms=round(seconds*1000);hours,ms=divmod(ms,3600000);minutes,ms=divmod(ms,60000);seconds,ms=divmod(ms,1000)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}'


def main():
    root=Path(__file__).resolve().parent;repo=root.parents[3]
    c=json.loads((root/'CONTRACT.json').read_text())
    elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(c['started_at_utc'])).total_seconds()
    if elapsed>c['maximum_seconds']:raise RuntimeError('Original forty-minute cap reached')
    for name in ['PROTECTED.json','DELIVERY_REPAIR_CODE_LOCK.json']:
        for p,h in json.loads((root/name).read_text()).items():
            if sha(repo/p)!=h:raise ValueError('Frozen file changed: '+p)
    def write(name,value):
        with (root/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
    raw=json.loads((root/'RAW_DECISIONS.json').read_text())
    if len(raw['rows'])!=4 or any(row['prediction'] is None for row in raw['rows']):raise ValueError('Four actual policy messages required')
    write('AUDIO_RENDER_REPAIR_ATTEMPT.json',dict(new_pose_calls=0,voice=c['queue']['voice']))
    private=repo/'benchmarks/private/four-component-set-replay-v1';audio=[];events=[]
    for row in raw['rows']:
        component=row['component'];pred=row['prediction'];text=private/(component+'-speech.txt');aiff=private/(component+'-speech-native.aiff')
        if text.exists():
            if text.read_text()!=pred['message']+'\n':raise ValueError('Existing speech text differs')
        else:
            with text.open('x') as f:f.write(pred['message']+'\n')
        if not aiff.exists():
            subprocess.run(['say','-v',c['queue']['voice'],'-r',str(c['queue']['words_per_minute']),'-f',str(text),'-o',str(aiff)],check=True)
        duration=float(probe(aiff)['format'].get('duration',0))
        if not .1<duration<12:raise ValueError('Invalid utterance duration')
        audio.append(dict(component=component,path=str(aiff),sha256=sha(aiff),duration_seconds=duration,text=pred['message']))
        events.append(dict(id=component,component=component,outcome=pred['outcome'],message=pred['message'],evidence_time=row['evidence_time'],duration_seconds=duration,valid_until=c['valid_until_source_seconds'][component]))
    start,end=c['source']['presentation_source_seconds'];duration=end-start
    planned=schedule(events,start,end,pause_seconds=c['queue']['pause_seconds'],max_age_seconds=c['queue']['max_age_seconds'])
    assert planned['raw_events']==events
    for a,b in zip(planned['scheduled'],planned['scheduled'][1:]):assert b['start']>=a['end']+c['queue']['pause_seconds']-1e-9
    assert all(start<=v['start']<v['end']<=min(end,v['valid_until']) for v in planned['scheduled'])
    write('AUDIO_INPUTS.json',dict(voice=c['queue']['voice'],language='English',words_per_minute=c['queue']['words_per_minute'],audio=audio))
    write('SCHEDULE.json',planned)
    subtitles=private/'actual-cues.srt';blocks=[]
    for i,v in enumerate(planned['scheduled'],1):
        label={'feet':'Foot direction','stance':'Stance width','hips':'Hip movement','torso':'Torso inclination'}[v['component']]
        blocks.append(f'{i}\n{srt_time(v["start"]-start)} --> {srt_time(v["end"]-start)}\n{label} — {v["outcome"]}\n'+textwrap.fill(v['message'],width=43)+'\n')
    with subtitles.open('x') as f:f.write('\n'.join(blocks))
    title=private/'video-title.txt'
    with title.open('x') as f:f.write('Mirror PT | Healthfx complete squat demonstrations')
    font=Path('/System/Library/Fonts/Supplemental/Arial.ttf')
    if not font.exists():raise ValueError('Expected installed font missing')
    offset=start-c['source']['prepared_clip_source_seconds'][0]
    vf=f"trim=start={offset}:end={offset+duration},setpts=PTS-STARTPTS,pad=iw:ih+96:0:28:color=0x111827,drawtext=fontfile={font}:textfile={title}:fontcolor=white:fontsize=15:x=8:y=6,subtitles={subtitles}:force_style='FontName=Arial,FontSize=14,Outline=1,BorderStyle=3,BackColour=&H00271811,Alignment=2,MarginV=8'"
    command=['ffmpeg','-nostdin','-v','error','-i',str(repo/c['source']['prepared_clip']),'-f','lavfi','-t',str(duration),'-i','anullsrc=r=44100:cl=mono']
    by_component={v['component']:v for v in audio}
    for event in planned['scheduled']:command+=['-i',by_component[event['component']]['path']]
    filters=[f'[0:v]{vf}[v]'];mix=['[1:a]']
    for i,event in enumerate(planned['scheduled'],2):
        delay=round((event['start']-start)*1000)
        filters.append(f'[{i}:a]asetpts=PTS-STARTPTS,adelay={delay}[cue{i}]');mix.append(f'[cue{i}]')
    filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    video=private/'healthfx-four-component-coaching.mp4'
    command+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-t',str(duration),'-c:v','libx264','-preset','veryfast','-crf','23','-c:a','aac','-b:a','96k','-movflags','+faststart',str(video)]
    subprocess.run(command,check=True)
    mp3=private/'healthfx-four-component-coaching.mp3'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(video),'-vn','-c:a','libmp3lame','-q:a','3',str(mp3)],check=True)
    vp=probe(video);ap=probe(mp3)
    assert any(s['codec_type']=='audio' for s in vp['streams'])
    assert any(s['codec_type']=='video' for s in vp['streams'])
    assert abs(float(vp['format']['duration'])-duration)<.1
    assert abs(float(ap['format']['duration'])-duration)<.1
    volume=subprocess.run(['ffmpeg','-hide_banner','-i',str(mp3),'-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True).stderr
    if 'mean_volume: -inf' in volume or 'mean_volume:' not in volume:raise ValueError('Silent/missing speech audio')
    receipt=dict(video=dict(path=str(video),sha256=sha(video),bytes=video.stat().st_size,probe=vp),audio=dict(path=str(mp3),sha256=sha(mp3),bytes=mp3.stat().st_size,probe=ap),source_seconds=[start,end],scheduled=len(planned['scheduled']),discarded=planned['discarded'],no_overlap=True,pause_seconds=c['queue']['pause_seconds'],original_narration_removed=True,new_pose_calls=0,volume_lines=[line.strip() for line in volume.splitlines() if 'volume:' in line])
    write('MEDIA_VERIFICATION.json',receipt)
    print(json.dumps(dict(scheduled=[{k:v[k] for k in ['component','message','start','end']} for v in planned['scheduled']],discarded=planned['discarded'],video=str(video),audio=str(mp3))),flush=True)


if __name__=='__main__':main()
