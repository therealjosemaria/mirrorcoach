"""Local timestamped transcripts with source identity and explicit ASR uncertainty."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time


def subtitle_time(seconds):
    if not math.isfinite(seconds) or seconds<0:raise ValueError('Finite nonnegative subtitle time required')
    ms=round(seconds*1000);hours,ms=divmod(ms,3600000);minutes,ms=divmod(ms,60000);whole,ms=divmod(ms,1000)
    return f'{hours:02}:{minutes:02}:{whole:02},{ms:03}'


def validated_segments(segments,duration):
    output=[];previous=-1.
    for segment in segments:
        start=float(segment['start']);end=float(segment['end']);text=segment['text'].strip()
        if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<=end<=duration+.5 or start<previous:
            raise ValueError('ASR segment clocks must be ordered and source-bounded')
        previous=start;flags=[]
        if segment.get('avg_logprob',0)<-1:flags.append('low_average_log_probability')
        if segment.get('no_speech_prob',0)>.6:flags.append('possible_non_speech')
        if segment.get('compression_ratio',0)>2.4:flags.append('possible_repetition')
        if text:output.append({'start':start,'end':end,'text':text,'uncertainty_flags':flags,'words':segment.get('words',[])})
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--model',required=True,type=Path);p.add_argument('--model-receipt',required=True,type=Path);a=p.parse_args()
    import mlx_whisper
    model=json.loads(a.model_receipt.read_text());weight_sha=hashlib.sha256((a.model/'weights.npz').read_bytes()).hexdigest()
    if weight_sha!=model['files']['weights.npz']['sha256']:raise ValueError('Pinned ASR weights mismatch')
    for folder in sorted(a.root.iterdir()):
        if not folder.is_dir() or not (folder/'download.json').exists():continue
        receipt=json.loads((folder/'download.json').read_text());audio=folder/'speech.m4a';audio_sha=hashlib.sha256(audio.read_bytes()).hexdigest()
        if audio_sha!=receipt['audio_sha256']:raise ValueError('Audio identity mismatch')
        output=folder/'transcript.json'
        if output.exists():
            old=json.loads(output.read_text())
            if old['audio_sha256']==audio_sha and old['model_weight_sha256']==weight_sha:
                print(json.dumps({'id':folder.name,'cache_hit':True}),flush=True);continue
            raise ValueError('Existing transcript identity mismatch; preserve it before another run')
        started=time.perf_counter()
        raw=mlx_whisper.transcribe(str(audio),path_or_hf_repo=str(a.model),language='en',temperature=0.,word_timestamps=True,condition_on_previous_text=False,verbose=None)
        elapsed=time.perf_counter()-started;segments=validated_segments(raw['segments'],receipt['duration_seconds'])
        report={'source':receipt['source'],'audio_sha256':audio_sha,'video_sha256':receipt['video_sha256'],'duration_seconds':receipt['duration_seconds'],
                'model':model['model'],'model_revision':model['revision'],'model_weight_sha256':weight_sha,'asr_seconds':elapsed,
                'segments':segments,'text':' '.join(s['text'] for s in segments),'review_status':'machine_transcript_not_human_verified',
                'time_basis':'Decoded downloaded audio/video playback seconds, not movement phase or fault labels','raw_asr':raw}
        output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        header=receipt['source']['title']+'\n'+receipt['source']['creator']+'\n'+receipt['source']['page_url']+'\nMachine transcript; verify uncertain wording against the source audio.\n\n'
        (folder/'transcript.txt').write_text(header+'\n'.join(f"[{s['start']:.2f}–{s['end']:.2f}] {s['text']}" for s in segments)+'\n')
        (folder/'captions.srt').write_text('\n\n'.join(f"{i+1}\n{subtitle_time(s['start'])} --> {subtitle_time(s['end'])}\n{s['text']}" for i,s in enumerate(segments))+'\n')
        print(json.dumps({'id':folder.name,'segments':len(segments),'words':sum(len(s['words']) for s in segments),'asr_seconds':elapsed,'flagged_segments':sum(bool(s['uncertainty_flags']) for s in segments)}),flush=True)


if __name__=='__main__':main()
