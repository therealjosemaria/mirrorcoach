"""One phone-compatible video with received measurements and embedded Michael."""
import json,math,bisect,subprocess,wave,hashlib
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PRIVATE=ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13'
OUTPUT=ROOT/'docs/review-videos/washington-complete-local-coaching-michael.mp4'
FONT='/System/Library/Fonts/Supplemental/Arial.ttf'
BLUE='#72c7ff';GREEN='#8be6a3';YELLOW='#ffcf6f';WHITE='#f0f3f8';DIM='#a9b2c0'
def read(n):return json.loads((HERE/n).read_text())
def mix_audio(cues,manifest,duration,start):
    rate=24000;audio=np.zeros(math.ceil(duration*rate),dtype=np.float32);bank={r['message']:r for r in manifest['phrases']}
    for c in cues:
        p=PRIVATE/'michael-audio'/bank[c['message']]['file']
        with wave.open(str(p)) as f:
            assert f.getframerate()==rate and f.getnchannels()==1 and f.getsampwidth()==2
            samples=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768.
        i=round((c['start']-start)*rate);length=min(len(samples),round((c['effective_end']-c['start'])*rate),len(audio)-i)
        assert i>=0 and length>0;samples=samples[:length].copy()
        fade=min(240,len(samples)//2);samples[:fade]*=np.linspace(0,1,fade);samples[-fade:]*=np.linspace(1,0,fade)
        assert not np.any(audio[i:i+length]);audio[i:i+length]=samples
    assert np.isfinite(audio).all() and np.max(np.abs(audio))>.01 and np.max(np.abs(audio))<=1.
    return audio,rate
def main():
    assert not OUTPUT.exists(),'Preserve any previously rendered final'
    contract=read('CONTRACT.json');start,end=contract['source']['window'];duration=end-start
    poses=read('POSE_ARRIVALS.json');pt=[p['available_at'] for p in poses]
    timeline=read('TIMELINE.json');tt=[p['time'] for p in timeline];cues=read('COACH_REPLAY.json')['queue_starts']
    manifest=json.loads((PRIVATE/'michael-audio/MANIFEST.json').read_text())
    audio,rate=mix_audio(cues,manifest,duration,start);wav=PRIVATE/'embedded-mix.wav'
    with wave.open(str(wav),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((audio*32767).astype('<i2').tobytes())
    cap=cv2.VideoCapture(contract['source']['path']);fps=cap.get(cv2.CAP_PROP_FPS);cap.set(cv2.CAP_PROP_POS_FRAMES,math.floor(start*fps))
    current_index=math.floor(start*fps)-1;frame=None
    silent=PRIVATE/'overlay-silent.mp4'
    encoder=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','15',
        '-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p',str(silent)],stdin=subprocess.PIPE)
    fonts={s:ImageFont.truetype(FONT,s) for s in [17,19,21,23,25,28,30]}
    crop=(160,60,440,340);scale=2.;ox,oy=30,78
    def xy(x,y):return (ox+(x-crop[0])*scale,oy+(y-crop[1])*scale)
    def point(p,i):return xy(p[i][0]*640,p[i][1]*360)
    def latest(rows,times,t):
        index=bisect.bisect_right(times,t)-1
        return rows[index] if index>=0 else None
    for n in range(math.ceil(duration*15)):
        t=start+n/15;wanted=min(math.floor(t*fps),int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-1)
        while current_index<wanted:
            ok,frame=cap.read();assert ok;current_index+=1
        canvas=Image.new('RGB',(1280,720),'#111720');draw=ImageDraw.Draw(canvas)
        draw.text((28,16),'Mirror PT | Washington Park Chiropractic — Air Squat',font=fonts[28],fill=WHITE)
        draw.text((30,51),f'Clip {t-start:04.1f}s   •   Original {t:04.1f}s   •   Normal speed   •   Measured-delay offline replay',font=fonts[19],fill=DIM)
        image=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).crop(crop).resize((560,560),Image.Resampling.LANCZOS)
        canvas.paste(image,(ox,oy));draw=ImageDraw.Draw(canvas)
        pose=latest(poses,pt,t);state=latest(timeline,tt,t);g=pose['geometry'] if pose else {};view=state['view']
        if pose and pose['view']==view and t-pose['native_index']/fps<=1. and pose['points']:
            p=pose['points'];side=g.get('locked_leg','left');chain=(23,25,27) if side=='left' else (24,26,28)
            for a,b in zip(chain,chain[1:]):draw.line([point(p,a),point(p,b)],fill=YELLOW,width=4)
            for i in chain:draw.ellipse((point(p,i)[0]-4,point(p,i)[1]-4,point(p,i)[0]+4,point(p,i)[1]+4),fill=YELLOW)
            shoulder=tuple(sum(p[i][j] for i in [11,12])/2 for j in [0,1]);hip=tuple(sum(p[i][j] for i in [23,24])/2 for j in [0,1])
            s=xy(shoulder[0]*640,shoulder[1]*360);h=xy(hip[0]*640,hip[1]*360)
            draw.line([s,h],fill=GREEN,width=4);draw.line([h,(h[0],s[1])],fill=WHITE,width=2)
            if view=='front':
                for ids in [(11,12),(27,28)]:
                    a,b=[point(p,i) for i in ids];y=(a[1]+b[1])/2;draw.line([(a[0],y),(b[0],y)],fill=BLUE,width=4)
            draw.text((42,91),f'{view.upper()} VIEW',font=fonts[19],fill=WHITE,stroke_width=2,stroke_fill='#222222')
        def text(y,s,color=WHITE,size=21):draw.text((620,y),s,font=fonts[size],fill=color)
        active=state['activity'];label='EXERCISING' if active=='active' else 'SETUP / PAUSE' if active=='inactive' else 'WAITING FOR EVIDENCE'
        text(88,'ACTIVITY • VideoChat3-4B',BLUE,23);text(120,label,GREEN if active=='active' else YELLOW,25)
        if state['activity_capture'] is not None:
            text(158,f"Check {state['activity_processing']:.2f}s | frame age {t-state['activity_capture']:.2f}s",DIM,19)
        text(193,'LANDMARKS • MediaPipe Pose Full',BLUE,23)
        if pose:text(225,f"Pose age {t-pose['native_index']/fps:.2f}s | job {pose['processing_seconds']*1000:.0f}ms",DIM,19)
        text(266,'STANCE WIDTH',WHITE,23)
        st=g.get('stance') if pose and pose['view']==view else None
        if st:
            text(298,f"Retained {st['relative_width']:.3f} × selected reference",GREEN)
            text(327,'Accepted 0.900–1.100 × | MATCH',DIM,19)
        else:text(300,'Front-view stance not assessed here',DIM,19)
        text(366,'HIP BACK / KNEE BEND',WHITE,23)
        m=g.get('hip_measurement',{});h=next((a for a in pose['assessments'] if a['component']=='hips'),{}) if pose else {}
        if m.get('observable') and view=='side':
            text(397,f"Knee {m['knee_internal_degrees']:.1f}° | locked {g['locked_leg']} leg",YELLOW)
            text(427,f"Back {h['value']:+.1f}px vs standing | MATCH" if h.get('value') is not None else 'Waiting for an admitted lowering window',GREEN if h.get('value') is not None else DIM,19)
        else:text(399,'Requires admitted side-view lowering',DIM,19)
        text(465,'TORSO INCLINATION',WHITE,23)
        f=g.get('features');bank=g.get('torso_bank',{});regions=bank.get('accepted_intervals')
        if f and view=='side':
            text(497,f"Current {f['torso_degrees']:.1f}° from vertical",GREEN)
            if regions:
                text(527,'Accepted '+ ' or '.join(f'{a:.1f}–{b:.1f}°' for a,b in regions),DIM,19)
                relation=next(a['relation'] for a in pose['assessments'] if a['component']=='torso')
                text(555,{'inside':'MATCH','above':'Above selected region','below':'Below region — no reverse cue'}.get(relation,'Not admitted'),GREEN if relation=='inside' else YELLOW,19)
            else:text(529,'No comparable fitted reference at this pose',DIM,19)
        else:text(499,'Requires a comparable side-view pose',DIM,19)
        text(600,'Selected reference ranges; no universal form claim.',DIM,17)
        speaking=next((c for c in cues if c['start']<=t<c['effective_end']),None)
        draw.rounded_rectangle((24,652,1256,708),radius=9,fill='#253b32' if speaking else '#202936')
        draw.text((40,665),'Michael: '+speaking['message'] if speaking else 'Coach quiet — no new cue to deliver',font=fonts[25],fill=WHITE if speaking else DIM)
        encoder.stdin.write(canvas.tobytes())
        if n in (30,140,195,230,285):canvas.save(PRIVATE/f'preview-{n}.jpg',quality=88)
    encoder.stdin.close();assert encoder.wait()==0;cap.release()
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(silent),'-i',str(wav),'-map','0:v:0','-map','1:a:0',
        '-c:v','copy','-c:a','aac','-b:a','80k','-t',str(duration),'-movflags','+faststart',str(OUTPUT)],check=True)
    (HERE/'MEDIA.json').write_text(json.dumps(dict(file=str(OUTPUT),sha256=hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),bytes=OUTPUT.stat().st_size,
        duration=duration,display_crop=list(crop),crop_changes_measurements=False,source_unchanged=True,voice='Kokoro-82M Michael',
        original_audio_replaced=True,separate_audio_delivered=False),indent=2)+'\n')
    print(OUTPUT,OUTPUT.stat().st_size,flush=True)
if __name__=='__main__':main()
