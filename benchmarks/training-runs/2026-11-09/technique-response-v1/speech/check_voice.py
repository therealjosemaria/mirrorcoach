"""Bounded offline Michael synthesis; speech-only files remain private."""
import hashlib,json,time
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

HERE=Path(__file__).resolve().parent
PRIVATE=Path('/private/tmp/mirrorpt-technique-response-speech');PRIVATE.mkdir(exist_ok=True)
ASSETS=Path('/private/tmp/mirrorpt-kokoro-audition')
PHRASES=["Move your feet a little farther apart.","That's it. Keep your feet there.",
         'Good, keep your chest up.','Good, hips back.',
         'Better. Move your feet slightly wider.','Bring your feet a little closer together.',
         'Sit your hips back as you lower.','Raise your chest a little.']

def main():
    start=time.monotonic();model=Kokoro(str(ASSETS/'kokoro-v1.0.int8.onnx'),str(ASSETS/'voices-v1.0.bin'))
    load=time.monotonic()-start;rows=[];clips=[];clock=0.;sample_rate=None
    for i,text in enumerate(PHRASES):
        start=time.monotonic();audio,sr=model.create(text,voice='am_michael',lang='en-us')
        elapsed=time.monotonic()-start
        assert audio.ndim==1 and len(audio)>sr*.1 and np.isfinite(audio).all() and np.max(np.abs(audio))>0
        assert sample_rate in (None,sr);sample_rate=sr
        duration=len(audio)/sr
        sf.write(str(PRIVATE/f'cue-{i}.wav'),audio,sr)
        rows.append(dict(text=text,duration_seconds=duration,synthesis_seconds=elapsed,concat_start=clock,
                         concat_end=clock+duration,pcm_sha256=hashlib.sha256(audio.tobytes()).hexdigest()))
        clips.extend([audio,np.zeros(round(sr*1.2),dtype=audio.dtype)]);clock+=duration+1.2
    sf.write(str(PRIVATE/'voice-check.wav'),np.concatenate(clips),sample_rate)
    result=dict(model='Kokoro-82M v1.0 quantized ONNX',voice='am_michael',language='American English',
                purpose='private synthesis + transcription smoke check, not user listening or live latency',
                load_seconds=load,phrases=rows,sample_rate=sample_rate,all_finite_nonzero=True,
                standalone_audio_committed=False,maximum_phrases=8,maximum_transcription_calls=1)
    (HERE/'SYNTHESIS.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'phrases':len(rows),'duration_seconds':clock,'all_finite_nonzero':True}))
if __name__=='__main__':main()
