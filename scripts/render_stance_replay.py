"""Render the accepted sampled replay and a single local TTS instruction."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def replay_clock(rows):
    if len(rows)<2:raise ValueError('At least two chronological observations required')
    times=[r['source_pts_seconds'] for r in rows];step=times[1]-times[0]
    if step<=0 or any(abs(b-a-step)>1e-6 for a,b in zip(times,times[1:])):
        raise ValueError('Renderer requires verified uniform native sample spacing')
    events=[r for r in rows if r['emitted_cue'] is not None]
    if len(events)!=1:raise ValueError('Exactly one instruction event required')
    return dict(step=step,fps=1/step,duration=len(rows)*step,delay=events[0]['source_pts_seconds']-times[0],cue=events[0]['emitted_cue'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--attach-reference',action='store_true');a=p.parse_args();root=a.root
    if not json.loads((root/'BEHAVIOR.json').read_text())['passed']:raise ValueError('Accepted behavior required')
    if not json.loads((root/'overlay-review.json').read_text())['plausible']:raise ValueError('Visual review required')
    card=json.loads((root/'CARD.json').read_text());private=Path(card['packet_path']).parent
    if a.attach_reference:
        original=json.loads((root/'RENDER.json').read_text());clock=original['clock'];voice=private/'cue.aiff'
        if hashlib.sha256(voice.read_bytes()).hexdigest()!=original['voice_sha256']:raise ValueError('Original speech changed')
        reference=card['reference_image'];refpath=Path(reference['path'])
        if hashlib.sha256(refpath.read_bytes()).hexdigest()!=reference['sha256']:raise ValueError('Selected reference changed')
        from PIL import Image,ImageDraw,ImageFont
        ref=Image.open(refpath).convert('RGB');assert ref.size==(854,470)
        panel=private/'reference-panel-frames';panel.mkdir(exist_ok=False)
        font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)
        for path in sorted((private/'render-frames').glob('*.png')):
            canvas=Image.new('RGB',(1708,470));canvas.paste(Image.open(path),(0,0));canvas.paste(ref,(854,0));d=ImageDraw.Draw(canvas);d.rectangle((854,0,1708,34),fill='black');d.text((864,7),'Target stance — reference selected before replay',font=font,fill='white');canvas.save(panel/path.name)
        output=private/'ucla-setup-one-cue-with-reference.mp4'
        if output.exists():raise FileExistsError('No output overwrite')
        subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-framerate',str(clock['fps']),'-i',str(panel/'%03d.png'),'-i',str(voice),'-filter_complex',f"[1:a]adelay={clock['delay']*1000}:all=1,apad[a]",'-map','0:v','-map','[a]','-c:v','libx264','-preset','fast','-crf','28','-pix_fmt','yuv420p','-c:a','aac','-t',str(clock['duration']),'-movflags','+faststart',str(output)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)],text=True));video=next(s for s in probe['streams'] if s['codec_type']=='video')
        if (video['width'],video['height'])!=(1708,470) or abs(float(probe['format']['duration'])-clock['duration'])>.12:raise ValueError('Presentation geometry/clock mismatch')
        (root/'RENDER_REFERENCE.json').write_text(json.dumps(dict(output=str(output.resolve()),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size,voice_reused=True,voice_sha256=original['voice_sha256'],clock=clock,probe=probe,reference_sha256=reference['sha256']),indent=2)+'\n');print(str(output.resolve()));return
    output=private/'ucla-setup-one-cue.mp4';voice=private/'cue.aiff'
    if output.exists() or voice.exists():raise FileExistsError('No repeated voice/render job')
    rows=json.loads((root/'trace.json').read_text());clock=replay_clock(rows)
    subprocess.run(['/usr/bin/say','-v','Samantha','-r','180','-o',str(voice),clock['cue']],check=True)
    probe=lambda f:json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(f)],text=True))
    voice_seconds=float(probe(voice)['format']['duration'])
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
    render=private/'render-frames';render.mkdir(exist_ok=False)
    for row in rows:
        im=Image.open(private/(f"overlay-{row['index']:03d}.png"));draw=ImageDraw.Draw(im);t=row['source_pts_seconds']-rows[0]['source_pts_seconds']
        caption=clock['cue'] if clock['delay']<=t<=clock['delay']+voice_seconds else 'Collecting evidence' if t<clock['delay'] else 'Instruction complete; no repeat'
        draw.rectangle((0,440,854,470),fill='black');draw.text((8,444),caption,font=font,fill='white');im.save(render/(f"{row['index']:03d}.png"))
    subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','2','-framerate',str(clock['fps']),'-i',str(render/'%03d.png'),'-i',str(voice),'-filter_complex',f"[1:a]adelay={clock['delay']*1000}:all=1,apad[a]",'-map','0:v','-map','[a]','-c:v','libx264','-preset','fast','-crf','28','-pix_fmt','yuv420p','-c:a','aac','-t',str(clock['duration']),'-movflags','+faststart',str(output)],check=True)
    data=probe(output);streams=data['streams']
    if len(streams)!=2 or {s['codec_type'] for s in streams}!={'video','audio'}:raise ValueError('Missing audio/video stream')
    if abs(float(data['format']['duration'])-clock['duration'])>.12:raise ValueError('Replay clock mismatch')
    if clock['delay']+voice_seconds>=card['intervals']['settled'][0]-rows[0]['source_pts_seconds']:raise ValueError('Speech overlaps settled evaluation interval')
    meta=dict(output=str(output.resolve()),sha256=hashlib.sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size,clock=clock,voice='Samantha',rate_words_per_minute=180,voice_seconds=voice_seconds,voice_sha256=hashlib.sha256(voice.read_bytes()).hexdigest(),probe=data,limit='Sampled native-clock replay with final-frame hold;not live latency or exercise-speed assessment')
    (root/'RENDER.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k] for k in ['output','bytes','voice_seconds']}))


if __name__=='__main__':main()
