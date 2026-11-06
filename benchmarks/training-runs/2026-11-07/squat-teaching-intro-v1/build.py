"""Build a narrated squat introduction ahead of the preserved coaching video."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
PRIVATE=REPO/'benchmarks/private/squat-teaching-intro-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def schedule(durations,gap=1.2):
    if len(durations)!=4 or gap<1.2 or any(x<=0 for x in durations):raise ValueError('Four positive speech durations and a natural pause are required')
    out=[];start=0.4
    for duration in durations:
        out.append((start,start+duration));start+=duration+gap
    return out


def run(output):
    from PIL import Image,ImageDraw,ImageFont
    contract=json.loads((HERE/'CONTRACT.json').read_text());video=REPO/contract['source_video']
    if sha(video)!=contract['source_sha256']:raise ValueError('Protected existing video changed')
    if Path(output).exists():raise FileExistsError('Preserve existing video')
    PRIVATE.mkdir(parents=True,exist_ok=True)
    clips=[];durations=[]
    for i,message in enumerate(contract['intro']):
        clip=PRIVATE/f'cue-{i}.aiff';textfile=PRIVATE/f'cue-{i}.txt'
        if clip.exists() or textfile.exists():raise FileExistsError('Preserve prior speech')
        textfile.write_text(message)
        subprocess.run(['say','-v','Reed (English (US))','-r','170','-o',str(clip),message],check=True)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(clip)]))
        durations.append(float(info['format']['duration']));clips.append((clip,textfile))
    times=schedule(durations);intro_duration=round((times[-1][1]+1.4)*15+0.499999)/15
    still=PRIVATE/'setup.png';subprocess.run(['ffmpeg','-v','error','-n','-ss','1.0','-i',str(video),'-frames:v','1',str(still)],check=True)
    im=Image.open(still).convert('RGB');d=ImageDraw.Draw(im)
    d.rectangle((640,0,1119,639),fill='#0f172a');d.rectangle((0,430,639,639),fill='#172033')
    font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',19)
    small=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',15)
    for y,text in [(40,'LET US LEARN A SQUAT'),(90,'Listen to the instructions.'),(125,'Then follow the demonstration.'),(180,'Exercise: bodyweight squat'),(225,'Demonstration paused')]:d.text((660,y),text,font=font,fill='white')
    d.text((12,447),'PERSONAL TRAINER',font=small,fill='#cbd5e1');d.text((12,593),'English | American male voice',font=small,fill='#cbd5e1')
    card=PRIVATE/'instruction-card.png';im.save(card)
    cmd=['ffmpeg','-v','error','-n','-loop','1','-framerate','15','-t',str(intro_duration),'-i',str(card),'-i',str(video)]
    for clip,_ in clips:cmd+=['-i',str(clip)]
    cmd+=['-f','lavfi','-t',str(intro_duration),'-i','anullsrc=r=48000:cl=mono']
    draw=[]
    for (start,end),(_,textfile) in zip(times,clips):
        draw.append("drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:textfile="+str(textfile)+":fontsize=17:fontcolor=white:x=12:y=490:fix_bounds=1:enable='between(t,"+str(start)+","+str(end)+")'")
    # Display the same message, wrapped on the right, to avoid clipping long sentences.
    draw=[]
    import textwrap
    for i,((start,end),(_,textfile)) in enumerate(zip(times,clips)):
        lines=textwrap.wrap(contract['intro'][i],48)
        for j,line in enumerate(lines):
            linefile=PRIVATE/f'cue-{i}-line-{j}.txt';linefile.write_text(line)
            draw.append("drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:textfile="+str(linefile)+":fontsize=17:fontcolor=white:x=12:y="+str(485+27*j)+":enable='between(t,"+str(start)+","+str(end)+")'")
    filters=['[0:v]'+','.join(draw)+',setsar=1[v0]','[v0][1:v]concat=n=2:v=1:a=0[v]']
    for i,(start,end) in enumerate(times):filters.append(f'[{i+2}:a]aresample=48000,adelay={round(start*1000)}:all=1[a{i}]')
    filters.append('[6:a][a0][a1][a2][a3]amix=inputs=5:duration=first:normalize=0,volume=1.5[apre]')
    filters.append('[apre][1:a]concat=n=2:v=0:a=1[a]')
    cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','25','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-ar','48000','-ac','1','-movflags','+faststart','-map_metadata','-1',str(output)]
    subprocess.run(cmd,check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
    stream={s['codec_type']:s for s in info['streams']};assert stream['video']['codec_name']=='h264' and stream['audio']['codec_name']=='aac'
    duration=float(info['format']['duration']);assert abs(duration-(intro_duration+29))<.4
    decoded=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(output),'-f','null','-'],capture_output=True,text=True);assert decoded.returncode==0 and not decoded.stderr.strip()
    import re
    windows=[dict(start=a,end=b,message=message) for (a,b),message in zip(times,contract['intro'])]
    existing=json.loads((REPO/'benchmarks/training-runs/2026-11-06/reference-context-replay-v2/PHONE_PLAYBACK.json').read_text())
    windows.extend(dict(start=intro_duration+x['start'],message=x['message']) for x in existing['speech_windows'])
    for row in windows:
        test=subprocess.run(['ffmpeg','-hide_banner','-ss',str(row['start']),'-t','1.2','-i',str(output),'-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
        volume=re.search(r'mean_volume: ([-\d.]+) dB',test.stderr);assert volume and float(volume[1])>-40,(row,volume)
        row['mean_db']=float(volume[1])
    result=dict(output=str(output),sha256=sha(output),bytes=Path(output).stat().st_size,duration=duration,intro_duration=intro_duration,intro_speech=windows[:4],preserved_coaching=windows[4:],embedded_audio=True,voice='Reed (English (US))',source_sha256=contract['source_sha256'],new_pose_calls=0,reference_refits=0,neural_updates=0,strict_decode=True)
    (HERE/'MEDIA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':run(sys.argv[1])
