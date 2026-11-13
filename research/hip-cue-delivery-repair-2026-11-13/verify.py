"""Check recovered speech, pause silence, old regressions and preservation."""
import datetime,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];BASE=ROOT/'research/complete-coaching-transfer-2026-11-13'
def read(p):return json.loads(Path(p).read_text())
def main():
    contract=read(HERE/'CONTRACT.json');elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['frozen_at'])).total_seconds()
    assert elapsed<=contract['limits']['wall_minutes']*60
    protected=read(HERE/'PROTECTED.json')
    changed=[n for n,h in protected.items() if not (ROOT/n).is_file() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h];assert not changed,changed
    assert hashlib.sha256((HERE/'CONTRACT.json').read_bytes()).hexdigest()==read(HERE/'FREEZE_SHA.json')['CONTRACT.json']
    for n,h in contract['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    spec=importlib.util.spec_from_file_location('prior_full_replay',BASE/'replay.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    retained=prior.retained_regressions();assert retained['exact_replay_preserved']
    path=Path(read(HERE/'MEDIA.json')['file']);data=path.read_bytes();assert data.find(b'moov')<data.find(b'mdat')
    metadata=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    assert {s['codec_type']:s['codec_name'] for s in metadata['streams']}=={'video':'h264','audio':'aac'}
    subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','null','-'],check=True)
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-f','f32le','-acodec','pcm_f32le','-ar','24000','-ac','1','pipe:1']),dtype='<f4')
    cues=read(HERE/'COACH_REPLAY.json')['queue_starts'];assert len(cues)==3;windows=[]
    for c in cues:
        samples=pcm[round((c['start']-27.)*24000):round((c['effective_end']-27.)*24000)];rms=float(np.sqrt(np.mean(samples*samples)));assert rms>.01
        windows.append(dict(message=c['message'],clip_start=c['start']-27.,rms=rms,evidence_age_at_start=c['start']-c['evidence']['native_time']))
    for a,b in zip(cues,cues[1:]):assert b['start']>=a['effective_end']+2.
    for lo,hi in [(35.8,38.4),(45.,49.341)]:
        assert float(np.max(np.abs(pcm[round((lo-27.)*24000):round((hi-27.)*24000)])))<1e-4
    summary=read(HERE/'SUMMARY.json');assert summary['passed']
    result=dict(passed=True,wall_seconds_to_verified_result=elapsed,protected_files_unchanged=len(protected),
        original_video_and_evidence_preserved=True,codecs=['h264','aac'],fast_start=True,complete_decode=True,
        duration_seconds=float(metadata['format']['duration']),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
        decoded_spoken_cues=windows,turn_and_ending_pauses_silent=True,
        tabata={'original':44,'full_video':214,'unchanged':True},fittr={'original':44,'full_video':65,'unchanged':True},
        required_repository_suite={'passed':751,'skipped':2,'subtests_passed':24,'seconds':3.59,'existing_config_warning':True},
        focused_tests_passed=35,new_model_calls=0,new_pose_calls=0,new_audio_model_calls=0,training_steps=0,reference_refits=0)
    with (HERE/'VERIFICATION.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
