"""Only supported next-batch entry point; previews must be approved before transfers.
Run --execute after actual preview evidence. Finalize only after saved-context review.
No license search/filter; registry is a work index, inventory manifest remains truth.
"""
import argparse,json,pathlib,subprocess,hashlib,os
try:
 from .acquisition_registry import Registry,Blocked,migrate
except ImportError:
 from acquisition_registry import Registry,Blocked,migrate
def candidate_video(f):
    width,height=f.get('width') or 0,f.get('height') or 0
    return min(width,height) in (360,480) and max(width,height)<=854 and (f.get('vcodec') or '').startswith(('avc','h264')) and f.get('protocol')=='https'
def process(base,batch,execute=False):
    base=pathlib.Path(base);reg=migrate(base);results=[]
    for item in batch:
        value=item['url'];reg.add(item)
        # Only explicit new candidate evidence may advance an existing candidate;
        # never reset downloaded/rejected/denied/trashed/failed or active records.
        from acquisition_registry import canonical,now
        key,_=canonical(value)
        with reg.transaction() as rows:
            r=next(x for x in rows if x['key']==key)
            if r['status'] in ('candidate','queued') and not r.get('access_denied'):
                for k in ('preview','content_comparison','source_family','exercise_context','rights_metadata'):
                    if k in item:r[k]=item[k]
                r['updated_at']=now()
        target=base/item.get('target_name',key.split(':')[-1]+'-registered.mp4')
        if target.parent!=base or target.suffix!='.mp4':raise ValueError('target must be mp4 inside acquisition workspace')
        # Identical checks for dry preflight and actual reservation; dry run writes no lease.
        try:
            if not execute:
                # Reserve under lock, then release only this lease back to candidate.
                token=reg.reserve(value,target,item.get('expected_bytes',25000000),resume=item.get('resume_transient',False))
                with reg.transaction() as rows:
                    r=next(x for x in rows if x['key']==key and x.get('reservation')==token);r.update(status='candidate',reason='preflight_passed_no_transfer');r.pop('reservation',None)
                results.append({'url':value,'result':'preflight_passed_no_transfer'});continue
            token=reg.reserve(value,target,item.get('expected_bytes',25000000),resume=item.get('resume_transient',False))
        except Blocked as e:results.append({'url':value,'result':'blocked_before_download','reason':str(e)});continue
        try:
            metadata=base/item['metadata_file'];m=json.load(open(metadata));duration=m['duration']
            def size(f):return f.get('filesize') or f.get('filesize_approx') or (f.get('tbr') or f.get('abr') or 0)*duration*125
            vs=[f for f in m['formats'] if candidate_video(f)]
            aa=[f for f in m['formats'] if (f.get('acodec') or '').startswith('mp4a') and f.get('vcodec')=='none' and f.get('protocol')=='https']
            original_aa=[f for f in aa if 'original' in (f.get('format_note') or '').lower()]
            if original_aa:aa=original_aa
            elif len({f.get('language') for f in aa if f.get('language')})>1:raise ValueError('original_audio_not_identified_preserve_source_language')
            pairs=[(v,a) for v in vs for a in aa if 0<size(v)+size(a)<24500000]
            if not pairs:raise ValueError('no_complete_video_audio_within_25MB')
            v,a=max(pairs,key=lambda x:(min(x[0]['height'],x[0]['width']),-size(x[1])))
            args=['ffmpeg','-nostdin','-n','-v','error']
            for f in (v,a):
                args+=['-rw_timeout','30000000']
                if (f.get('http_headers') or {}).get('User-Agent'):args+=['-user_agent',f['http_headers']['User-Agent']]
                args+=['-i',f['url']]
            args+=['-map','0:v','-map','1:a','-c','copy','-fs','25000000',str(target)]
            log=base/(target.stem+'.registered-download.log')
            with open(log,'x') as out:dl=subprocess.run(args,stdout=out,stderr=out,timeout=360)
            if dl.returncode:
                err=log.read_text();denied=any(x in err for x in ('403','429','401'))
                reg.fail(value,token,'access_denied' if denied else 'transient' if any(x in err for x in ('Connection reset','timed out')) else 'other','media transfer failed; see '+str(log),str(target) if target.exists() else None)
                results.append({'url':value,'result':'transfer_failed_no_automatic_retry'});continue
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(target)]))
            dec=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(target),'-f','null','-'],capture_output=True,timeout=120)
            verification={'decode_ok':dec.returncode==0,'audio_ok':any(s['codec_type']=='audio' for s in probe['streams']),'duration_complete':abs(float(probe['format']['duration'])-duration)<3,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'duration':float(probe['format']['duration']),'audio':next((s.get('codec_name') for s in probe['streams'] if s['codec_type']=='audio'),None),'selected_audio_format_id':a.get('format_id'),'selected_audio_language':a.get('language'),'selected_audio_note':a.get('format_note'),'saved_context_verified':False,'local_path':str(target),'reservation':token,'url':value}
            if not all(verification[k] for k in ('decode_ok','audio_ok','duration_complete')):raise ValueError('decode_audio_duration_verification_failed')
            (base/(target.stem+'.pending-context-verification.json')).write_text(json.dumps(verification,indent=2))
            results.append({'url':value,'result':'transfer_complete_pending_actual_saved_context_review','verification':str(base/(target.stem+'.pending-context-verification.json'))})
        except subprocess.TimeoutExpired:reg.fail(value,token,'transient','bounded timeout; preserve partial, explicit resume required',str(target) if target.exists() else None)
        except Exception as e:reg.fail(value,token,'other',str(e),str(target) if target.exists() else None);results.append({'url':value,'result':'failed','reason':str(e)})
    return results
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('batch');ap.add_argument('--base',default=str(pathlib.Path(__file__).parent));ap.add_argument('--execute',action='store_true');ap.add_argument('--finalize');a=ap.parse_args()
    if a.finalize:
        v=json.load(open(a.finalize))
        if not v.get('saved_context_evidence') or not v.get('saved_context_verified'):raise SystemExit('Saved actual-footage relevance/content comparison evidence required')
        Registry(pathlib.Path(a.base)/'acquisition-registry.json').finish(v['url'],v['reservation'],v)
    else:
        result=process(a.base,json.load(open(a.batch)),a.execute);out=pathlib.Path(a.base)/'registered-next-batch-results.json';out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
