"""Render a source clip followed by an evidence sheet and exported PT narration."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import textwrap

from scripts.render_guidance_prototype import audio_duration


def narration_schedule(cues, durations, source_seconds):
    if len(cues) != len(durations) or not cues:
        raise ValueError('Each cue needs an audio duration')
    clock = source_seconds + .5
    result = []
    for cue, duration in zip(cues, durations):
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError('Nonempty finite audio required')
        result.append(dict(cue, seconds=clock, audio_seconds=duration))
        clock += duration + .4
    return result, clock


def display_window(source_frames,fps,start,end,plan=None):
    duration=source_frames/fps
    end=duration if end is None else end
    if any(not math.isfinite(x) for x in (start,end)) or not 0<=start<end<=duration:
        raise ValueError('Finite source-bounded display window required')
    first=math.ceil(start*fps);stop=math.floor(end*fps)
    if first>=stop:raise ValueError('At least one displayed frame required')
    if first!=0 or stop!=source_frames:
        if not plan:raise ValueError('Cropping requires an explicit evidence plan')
        if any(t<first/fps or t>(stop-1)/fps for t in plan['times']):
            raise ValueError('Display window must contain every support frame')
    return first,stop


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('video', 'sheet', 'review', 'output'):
        p.add_argument('--' + name, required=True, type=Path)
    p.add_argument('--label', required=True)
    p.add_argument('--clip-start',type=float,default=0.)
    p.add_argument('--clip-end',type=float)
    a = p.parse_args()
    import cv2
    import numpy as np
    r = json.loads(a.review.read_text())
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    if digest(a.video) != r['source_video_sha256'] or digest(a.sheet) != r['sheet_sha256']:
        raise ValueError('Video/evidence identity mismatch')
    if r['review_mode'] != 'offline_retrospective':
        raise ValueError('Only explicitly offline reviews can be rendered')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    work = a.output.with_suffix(''); work.mkdir(exist_ok=True)
    cap = cv2.VideoCapture(str(a.video))
    fps = cap.get(cv2.CAP_PROP_FPS); source_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or abs(fps - 16) > 1e-6 or source_frames <= 0:
        raise ValueError('Prepared CFR16 video required')
    first,stop=display_window(source_frames,fps,a.clip_start,a.clip_end,r.get('evidence_plan'))
    n=stop-first;cap.set(cv2.CAP_PROP_POS_FRAMES,first)
    durations = []
    for i, cue in enumerate(r['pt_cues']):
        textfile = work / f'cue-{i}.txt'; textfile.write_text(cue['text'])
        audio = work / f'cue-{i}.aiff'
        subprocess.run(['/usr/bin/say', '-r', '175', '-f', str(textfile), '-o', str(audio)], check=True, capture_output=True)
        durations.append(audio_duration(subprocess.check_output(['/opt/homebrew/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', str(audio)])))
    schedule, end = narration_schedule(r['pt_cues'], durations, n / fps)
    frames = math.ceil(end * fps); sheet = cv2.imread(str(a.sheet))
    if sheet is None: raise ValueError('Evidence image unavailable')
    temporary = work / 'silent.mp4'
    writer = cv2.VideoWriter(str(temporary), cv2.VideoWriter_fourcc(*'mp4v'), fps, (1200, 760))
    if not writer.isOpened(): raise ValueError('Video encoder unavailable')
    human_actions=r.get('speech_policy')=='specific_actions_v1';last_source=None
    for index in range(frames):
        t = index / fps
        if index < n:
            ok, image = cap.read()
            if not ok: raise ValueError('Truncated source')
            last_source=image
        else: image = last_source if human_actions else sheet
        canvas = np.full((760, 1200, 3), (29, 25, 22), np.uint8)
        scale = min(720 / image.shape[1], 610 / image.shape[0])
        resized = cv2.resize(image, (round(image.shape[1]*scale), round(image.shape[0]*scale)))
        x = (720-resized.shape[1])//2; y = 80+(610-resized.shape[0])//2
        canvas[y:y+resized.shape[0], x:x+resized.shape[1]] = resized
        def text(line, x, y, color=(240, 240, 240), size=.52):
            cv2.putText(canvas, line, (x,y), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)
        text('MIRROR PT - PERSONAL TRAINER' if human_actions else 'MIRROR PT - OFFLINE COMPONENT REVIEW', 18, 27, (140,220,255), .65)
        text(a.label, 18, 56)
        if human_actions:
            text('OFFLINE COACHING DEMO',18,742,(150,220,255),.48)
            text('NEXT REP' if index>=n else 'RECORDED REPETITION',740,140,(170,245,180),.72)
            row=230
            if index>=n:
                for cue in schedule:
                    active=cue['seconds']<=t<cue['seconds']+cue['audio_seconds']
                    for line in textwrap.wrap(cue['text'],width=32):
                        text(line,740,row,(140,240,170) if active else (240,240,240),.65);row+=38
                    row+=48
            text('Analysis and evidence in the report',740,714,size=.46)
        else:
            text(f'SOURCE CLIP: {(first+index)/fps:.2f}s' if index < n else 'REVIEW EVIDENCE - SELECTED FRAMES', 18, 715, (150,220,255))
            text('Precomputed narration after clip; not live latency', 18, 742, size=.47)
            knee = r['knee_range']; angle = knee['estimated_mean_excursion_degrees']
            text('ESTIMATED KNEE EXCURSION', 740, 105, (170,245,180))
            text(f'{angle:.1f} degrees, relative to standing' if angle is not None else 'Unmeasured', 740, 134)
            tempo = knee.get('tempo_seconds')
            if tempo:text(f"Down {tempo['descent']:.2f}s / Up {tempo['ascent']:.2f}s", 740, 165)
            text('Torso: '+r['posture']['state'], 740, 208)
            text('Foot position: '+r['foot_position']['state'], 740, 237)
            text('Toes: '+r['foot_position']['toe_direction'].replace('_',' '), 740, 266)
            text('PT FEEDBACK', 740, 315, (170,245,180))
            row = 348
            for cue in schedule:
                active = cue['seconds'] <= t < cue['seconds']+cue['audio_seconds']
                for line in textwrap.wrap(cue['text'], width=46):
                    text(line, 740, row, (140,240,170) if active else (220,220,220), .48); row += 23
                row += 18
            text('Contact / flat floor: appearance estimate', 740, 687, size=.47)
            text('No force, pressure or spinal assessment', 740, 712, size=.47)
            text('Experimental feedback, not expert-validated', 740, 737, size=.46)
        writer.write(canvas)
    cap.release(); writer.release()
    command = ['/opt/homebrew/bin/ffmpeg', '-v', 'error', '-y', '-i', str(temporary)]
    for i in range(len(schedule)): command += ['-i', str(work/f'cue-{i}.aiff')]
    filters = [f'[{i+1}:a]adelay={round(c["seconds"]*1000)}:all=1[a{i}]' for i,c in enumerate(schedule)]
    filters.append(''.join(f'[a{i}]' for i in range(len(schedule))) + f'amix=inputs={len(schedule)}:normalize=0[audio]')
    command += ['-filter_complex', ';'.join(filters), '-map', '0:v', '-map', '[audio]', '-c:v', 'libx264', '-crf', '23', '-c:a', 'aac', '-t', str(frames/fps), '-movflags', '+faststart', str(a.output)]
    subprocess.run(command, check=True, capture_output=True)
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(a.output),'-f','null','-'], check=True, capture_output=True)
    probe = json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','stream=codec_type,nb_frames:format=duration','-of','json',str(a.output)]))
    assert any(s['codec_type']=='audio' for s in probe['streams'])
    assert int(next(s for s in probe['streams'] if s['codec_type']=='video')['nb_frames']) == frames
    metadata = {'label':a.label, 'source_seconds':source_frames/fps,'display_start_seconds':first/fps,'display_end_seconds':stop/fps,'display_excerpt_seconds':n/fps, 'duration_seconds':frames/fps, 'sha256':digest(a.output), 'bytes':a.output.stat().st_size,
                'review_sha256':digest(a.review), 'schedule':schedule,'presentation':'human_actions' if human_actions else 'diagnostic_panel', 'mode':'Offline clip then feedback, speech exported to file only', 'decode_verified':True}
    a.output.with_suffix('.json').write_text(json.dumps(metadata,indent=2)+'\n')
    temporary.unlink(); print(json.dumps(metadata,indent=2))


if __name__ == '__main__': main()
