"""Frozen native-frame MediaPipe Pose Full inference; no fitting or retries."""
import hashlib,json,os,socket,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PRIVATE=ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13'
os.environ.setdefault('MPLCONFIGDIR',str(PRIVATE/'matplotlib'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    import numpy as np,mediapipe as mp
    assert mp.__version__=='0.10.21'
    def blocked(*a,**k):raise RuntimeError('Offline pose inference')
    socket.socket.connect=blocked;socket.create_connection=blocked
    for name,h in json.loads((HERE/'POSE_RUNTIME_PREFLIGHT.json').read_text())['asset_hashes'].items():
        assert sha(Path(mp.__file__).parent/name)==h
    manifest=json.loads((HERE/'POSE_INPUTS.json').read_text());assert sha(manifest['file'])==manifest['sha256']
    data=np.load(manifest['file']);assert len(data['frames'])==len(manifest['cases'])<=128
    started=time.perf_counter()
    with mp.solutions.pose.Pose(static_image_mode=True,model_complexity=1,smooth_landmarks=False,
              enable_segmentation=False,min_detection_confidence=.5) as model:
        load=time.perf_counter()-started
        with (HERE/'POSE.jsonl').open('x') as out,(HERE/'POSE_ATTEMPTS.jsonl').open('x') as ledger:
            for n,(frame,case) in enumerate(zip(data['frames'],manifest['cases']),1):
                assert frame.shape==(360,640,3)
                ledger.write(json.dumps(dict(call=n,**case))+'\n');ledger.flush()
                frame.flags.writeable=False;t=time.perf_counter();result=model.process(frame);elapsed=time.perf_counter()-t
                points=None if result.pose_landmarks is None else [[p.x,p.y,p.z,p.visibility] for p in result.pose_landmarks.landmark]
                if points is not None:assert np.isfinite(points).all() and len(points)==33
                out.write(json.dumps(dict(**case,points=points,processing_seconds=elapsed),allow_nan=False)+'\n');out.flush()
                if n%20==0:print('POSE',n,round(elapsed,3),flush=True)
    (HERE/'POSE_RUN.json').write_text(json.dumps(dict(model='MediaPipe Pose Full',version=mp.__version__,calls=n,load_seconds=load,
        elapsed_seconds=time.perf_counter()-started,training_steps=0,retries=0),indent=2)+'\n')
if __name__=='__main__':main()
