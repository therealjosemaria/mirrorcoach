"""Prepare approved Michael phrases on the existing local Pi runtime."""
import argparse,hashlib,json,socket,time
from pathlib import Path

def main():
    a=argparse.ArgumentParser();a.add_argument('phrases');a.add_argument('output');v=a.parse_args()
    import numpy as np,soundfile as sf
    from kokoro_onnx import Kokoro
    def blocked(*args,**kwargs):raise RuntimeError('Offline speech cache generation')
    socket.socket.connect=blocked;socket.create_connection=blocked
    assets=Path('/tmp/mirrorpt-kokoro-michael-v1');out=Path(v.output);out.mkdir(exist_ok=False)
    expected={'kokoro-v1.0.int8.onnx':'6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb',
              'voices-v1.0.bin':'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'}
    for name,h in expected.items():assert hashlib.sha256((assets/name).read_bytes()).hexdigest()==h
    started=time.perf_counter();model=Kokoro(str(assets/'kokoro-v1.0.int8.onnx'),str(assets/'voices-v1.0.bin'));load=time.perf_counter()-started
    phrases=json.loads(Path(v.phrases).read_text());assert len(phrases)<=35;rows=[]
    for i,text in enumerate(phrases):
        t=time.perf_counter();audio,sr=model.create(text,voice='am_michael',lang='en-us');elapsed=time.perf_counter()-t
        assert np.isfinite(audio).all() and audio.ndim==1 and np.max(np.abs(audio))>.01
        path=out/f'cue-{i}.wav';sf.write(path,audio,sr);check,rate=sf.read(path);assert rate==sr and len(check)==len(audio)
        rows.append(dict(message=text,file=path.name,duration_seconds=len(audio)/sr,sample_rate=sr,
                         generation_seconds=elapsed,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(i,text,round(elapsed,3),flush=True)
    (out/'MANIFEST.json').write_text(json.dumps(dict(model='Kokoro-82M v1.0int8ONNX',voice='am_michael',host='localPi5',
        assets=expected,load_seconds=load,phrases=rows,new_training=0),indent=2)+'\n')

if __name__=='__main__':main()
