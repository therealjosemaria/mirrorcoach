"""Preserve the measured visual replay; add only the recovered queued cue."""
import importlib.util,json,subprocess,wave,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE=ROOT/'research/complete-coaching-transfer-2026-11-13'
PRIVATE=ROOT/'benchmarks/private/hip-cue-delivery-repair-2026-11-13'
OUTPUT=ROOT/'docs/review-videos/washington-coaching-hip-delivery-fixed-michael.mp4'
def read(p):return json.loads(Path(p).read_text())
def main():
    assert not OUTPUT.exists()
    spec=importlib.util.spec_from_file_location('prior_video_renderer',BASE/'render.py')
    renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
    contract=read(BASE/'CONTRACT.json');start,end=contract['source']['window']
    old=read(BASE/'COACH_REPLAY.json')['queue_starts'];cues=read(HERE/'COACH_REPLAY.json')['queue_starts']
    assert [(c['message'],c['start'],c['effective_end']) for c in cues if c['component']!='hips']==[(c['message'],c['start'],c['effective_end']) for c in old]
    new=[c for c in cues if c['component']=='hips'];assert len(new)==1
    hip=new[0];assert hip['message']=='Good, hips back.'
    manifest=read(renderer.PRIVATE/'michael-audio/MANIFEST.json')
    audio,rate=renderer.mix_audio(cues,manifest,end-start,start)
    wav=PRIVATE/'embedded-mix.wav'
    with wave.open(str(wav),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((audio*32767).astype('<i2').tobytes())
    image=Image.new('RGBA',(1280,720),(0,0,0,0));draw=ImageDraw.Draw(image)
    font='/System/Library/Fonts/Supplemental/Arial.ttf'
    draw.rounded_rectangle((24,652,1256,708),radius=9,fill='#253b32')
    draw.text((40,665),'Michael: '+hip['message'],font=ImageFont.truetype(font,25),fill='#f0f3f8')
    draw.rectangle((615,623,1275,647),fill='#111720')
    draw.text((620,625),f"Hip affirmation: observed lowering at original {hip['evidence']['native_time']:.1f}s",
              font=ImageFont.truetype(font,17),fill='#a9b2c0')
    overlay=PRIVATE/'recovered-cue-overlay.png';image.save(overlay)
    lo,hi=hip['start']-start,hip['effective_end']-start
    filtergraph=f"[0:v][2:v]overlay=0:0:enable='between(t,{lo:.9f},{hi:.9f})'[v]"
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(renderer.OUTPUT),'-i',str(wav),'-loop','1','-i',str(overlay),
        '-filter_complex',filtergraph,'-map','[v]','-map','1:a:0','-c:v','libx264','-preset','veryfast','-crf','24',
        '-pix_fmt','yuv420p','-r','15','-c:a','aac','-b:a','80k','-t',str(end-start),'-movflags','+faststart',str(OUTPUT)],check=True)
    (HERE/'MEDIA.json').write_text(json.dumps(dict(file=str(OUTPUT),bytes=OUTPUT.stat().st_size,
        sha256=hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),source_visuals='Prior measured replay, with only recovered-cue caption/provenance added.',
        original_video_preserved=True,voice='Kokoro-82M Michael',new_audio_model_calls=0,separate_audio_delivered=False),indent=2)+'\n')
    print(OUTPUT,OUTPUT.stat().st_size)
if __name__=='__main__':main()
