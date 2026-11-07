"""Render one offline, three-source teaching-language review with embedded audio."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from mirrorcoach.natural_squat_teaching import introduction, feedback

OUT = ROOT / 'benchmarks/private/natural-coaching-three-videos-v1'
HERE = Path(__file__).resolve().parent
VIDEO = ROOT / 'docs/review-videos/three-squat-examples-natural-michael-final.mp4'


def run(args):
    subprocess.run(args, check=True)


def make_speech():
    import soundfile as sf
    from kokoro_onnx import Kokoro
    model = Kokoro('/private/tmp/mirrorpt-kokoro-audition/kokoro-v1.0.int8.onnx',
                   '/private/tmp/mirrorpt-kokoro-audition/voices-v1.0.bin')
    messages = list(introduction()[:3]) + [feedback(stance='matches'), feedback(hips='matches')]
    result = []
    for i, message in enumerate(messages):
        audio, rate = model.create(message, voice='am_michael', lang='en-us')
        path = OUT / f'voice-{i}.wav'
        sf.write(path, audio, rate)
        result.append({'message': message, 'duration': len(audio) / rate, 'path': str(path)})
    return result


def schedule(rows):
    starts = [0.25]
    for row in rows[:2]:
        starts.append(starts[-1] + row['duration'] + 0.35)
    # The known stance was matched at Healthfx 54.4 s; retain through the set.
    starts.append(max(7.4, starts[-1] + rows[2]['duration'] + 0.45))
    # PureGym's hip-back observation is from source 4.0 s (clip starts at 2.5 s).
    starts.append(max(17.8 + 1.5, starts[-1] + rows[3]['duration'] + 0.45))
    events = [dict(row, start=round(start, 3)) for row, start in zip(rows, starts)]
    if events[3]['start'] + events[3]['duration'] > 17.8:
        raise ValueError('Healthfx feedback does not fit the observed set')
    if events[4]['start'] + events[4]['duration'] > 21.9:
        raise ValueError('PureGym feedback does not fit its clip')
    return events


def render():
    OUT.mkdir(parents=True, exist_ok=True)
    if VIDEO.exists():
        raise ValueError('Refusing to overwrite existing review video')
    rows = make_speech()
    events = schedule(rows)
    sources = [
        (ROOT/'benchmarks/private/three-component-full-replay-v1/healthfx-original.mp4', 47, 17.8, 'HEALTHFX - FRONT VIEW'),
        (Path('/private/tmp/mirrorpt-puregym-review.mp4'), 2.5, 4.1, 'PUREGYM - SIDE VIEW'),
        (Path('/private/tmp/mirrorpt-athletic-review.mp4'), 1.5, 4.9, 'ATHLETIC - SIDE VIEW'),
    ]
    for i, (path, start, duration, label) in enumerate(sources):
        video_filter = ("scale=640:560:force_original_aspect_ratio=decrease,"
                        "pad=640:560:(ow-iw)/2:(oh-ih)/2:color=black,"
                        "pad=640:680:0:0:color=0x172033,setsar=1,fps=15,"
                        f"drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:text='{label}':"
                        "fontcolor=white:fontsize=17:x=14:y=14:box=1:boxcolor=black@0.7")
        run(['ffmpeg','-v','error','-y','-ss',str(start),'-t',str(duration),'-i',str(path),
             '-an','-vf',video_filter,'-c:v','libx264','-preset','veryfast','-crf','25',
             '-pix_fmt','yuv420p',str(OUT/f'part-{i}.mp4')])
    concat = OUT/'concat.txt'
    concat.write_text(''.join(f"file '{OUT / f'part-{i}.mp4'}'\n" for i in range(3)))
    joined = OUT/'joined.mp4'
    run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(joined)])
    duration = sum(x[2] for x in sources)
    cmd = ['ffmpeg','-v','error','-n','-i',str(joined)]
    for event in events:
        cmd += ['-i',event['path']]
    cmd += ['-f','lavfi','-t',str(duration),'-i','anullsrc=r=48000:cl=mono']
    filters = [f'[{i+1}:a]aresample=48000,adelay={round(e["start"]*1000)}:all=1[a{i}]' for i,e in enumerate(events)]
    filters.append(f'[{len(events)+1}:a]'+''.join(f'[a{i}]' for i in range(len(events)))+f'amix=inputs={len(events)+1}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    import textwrap
    draw = []
    for i,event in enumerate(events):
        for j,line in enumerate(textwrap.wrap(event['message'], 48)):
            text = OUT/f'caption-{i}-{j}.txt'
            text.write_text(line)
            draw.append(f"drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:textfile='{text}':fontsize=20:fontcolor=white:x=15:y={580+j*30}:enable='between(t,{event['start']},{event['start']+event['duration']})'")
    filters.append('[0:v]'+','.join(draw)+'[v]')
    run(cmd+['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]',
             '-c:v','libx264','-preset','veryfast','-crf','25','-pix_fmt','yuv420p',
             '-c:a','aac','-b:a','96k','-ar','48000','-movflags','+faststart','-t',str(duration),str(VIDEO)])
    public = [{k:v for k,v in e.items() if k != 'path'} for e in events]
    (HERE/'MEDIA.json').write_text(json.dumps({'events':public,'video':str(VIDEO.relative_to(ROOT)),
        'sha256':hashlib.sha256(VIDEO.read_bytes()).hexdigest(),'duration_seconds':duration,
        'source_ranges':[['Healthfx',47,64.8],['PureGym',2.5,6.6],['Athletic',21.5,26.4]],
        'pose_calls':0,'training':0,'voice':'Kokoro-82M ONNX am_michael'},indent=2)+'\n')
    print(json.dumps(public, indent=2))


if __name__ == '__main__':
    render()
