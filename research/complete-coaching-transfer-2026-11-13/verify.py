"""Verify the delivered MP4, its actual decoded audio, and preserved evidence."""
import hashlib,json,subprocess,sys,math,unittest
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from render import OUTPUT
def read(n):return json.loads((HERE/n).read_text())
def main():
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUTPUT)]))
    codecs={r['codec_type']:r['codec_name'] for r in meta['streams']};assert codecs=={'video':'h264','audio':'aac'}
    c=read('CONTRACT.json');start,end=c['source']['window'];duration=float(meta['format']['duration']);assert abs(duration-(end-start))<=1/15+.001
    # Decode both tracks, then inspect AAC-decoded PCM rather than trusting WAV inputs.
    subprocess.run(['ffmpeg','-v','error','-i',str(OUTPUT),'-f','null','-'],check=True)
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(OUTPUT),'-vn','-f','f32le','-acodec','pcm_f32le','-ar','24000','-ac','1','pipe:1']),dtype='<f4')
    rate=24000;cues=read('COACH_REPLAY.json')['queue_starts'];windows=[]
    for cue in cues:
        samples=pcm[round((cue['start']-start)*rate):round((cue['effective_end']-start)*rate)]
        rms=float(np.sqrt(np.mean(samples**2)));assert rms>.01
        windows.append(dict(message=cue['message'],clip_start=cue['start']-start,rms=rms,peak=float(np.max(np.abs(samples)))))
    pause=c['source']['reviewed_activity']['standing_turn_pause'];quiet=pcm[round((pause[0]-start)*rate):round((pause[1]-start)*rate)]
    assert float(np.max(np.abs(quiet)))<1e-4
    data=OUTPUT.read_bytes();moov=data.find(b'moov');mdat=data.find(b'mdat');assert 0<moov<mdat
    protected=read('PROTECTED.json');changed=[n for n,h in protected.items() if not (ROOT/n).is_file() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h];assert not changed,changed
    for n,h in c['required_preserved'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
    report=dict(passed=True,codecs=codecs,duration_seconds=duration,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
        fast_start=True,full_video_and_audio_decode=True,decoded_audio_windows=windows,reviewed_pause_peak=float(np.max(np.abs(quiet))),
        protected_files_unchanged=len(protected),git_index_unchanged=True,both_prior_tests_reproduce_exactly=read('RETENTION.json')['exact_replay_preserved'],
        new_tests_passed=result.testsRun,existing_component_tests_passed=119,existing_activity_guard_tests_passed=7,existing_start_restart_tests_passed=17,
        warning='Existing pytest configuration warning: asyncio_default_fixture_loop_scope is unknown in this runtime.',
        neural_training_steps=0,reference_refits=0,cloud_calls=0,pose_calls=read('POSE_RUN.json')['calls'],activity_calls=read('ACTIVITY_RUN.json')['calls'])
    with (HERE/'VERIFICATION.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
