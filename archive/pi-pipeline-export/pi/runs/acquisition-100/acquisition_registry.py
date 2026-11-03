"""Locked acquisition work registry. Collection manifests remain inventory authority."""
import contextlib,datetime,fcntl,hashlib,json,os,pathlib,re,shutil,urllib.parse,uuid
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
class Blocked(RuntimeError): pass
def canonical(value):
    if re.fullmatch(r'[A-Za-z0-9_-]{11}',value): return 'youtube:'+value,'https://www.youtube.com/watch?v='+value
    u=urllib.parse.urlsplit(value);host=(u.hostname or '').lower().removeprefix('www.')
    if host in ('youtu.be','youtube.com','m.youtube.com'):
        sid=u.path.strip('/').split('/')[0] if host=='youtu.be' else (urllib.parse.parse_qs(u.query).get('v',[None])[0] if u.path=='/watch' else u.path.strip('/').split('/')[-1])
        if sid and re.fullmatch(r'[A-Za-z0-9_-]{11}',sid):return 'youtube:'+sid,'https://www.youtube.com/watch?v='+sid
    if host=='instagram.com' and u.path.startswith(('/p/','/reel/','/reels/')):
        sid=u.path.strip('/').split('/')[1];return 'instagram:'+sid,'https://www.instagram.com/reel/'+sid+'/'
    if host=='dvidshub.net' and u.path.startswith('/video/'):
        sid=u.path.strip('/').split('/')[1];return 'dvids:'+sid,'https://www.dvidshub.net/video/'+sid
    path=u.path.rstrip('/') or '/';clean=urllib.parse.urlunsplit(('https',host,path,'',''))
    return 'url:'+clean,clean
class Registry:
    def __init__(self,path):self.path=pathlib.Path(path);self.lock=self.path.with_suffix('.lock')
    @contextlib.contextmanager
    def transaction(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with open(self.lock,'a+') as lk:
            fcntl.flock(lk,fcntl.LOCK_EX)
            rows=json.loads(self.path.read_text()) if self.path.exists() else []
            yield rows
            tmp=self.path.with_name(self.path.name+'.'+uuid.uuid4().hex+'.tmp')
            with open(tmp,'x') as f:json.dump(rows,f,indent=2);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
    def add(self,record):
        key,url=canonical(record.get('url') or record['source_id'])
        with self.transaction() as rows:
            old=next((r for r in rows if r['key']==key),None)
            if old:return old
            r=dict(record,key=key,canonical_url=url,created_at=now(),updated_at=now());r.setdefault('status','candidate');rows.append(r);return r
    def reserve(self,value,target,expected_bytes,*,resume=False,min_free_bytes=512*1024**2):
        key,_=canonical(value);target=pathlib.Path(target)
        with self.transaction() as rows:
            r=next((r for r in rows if r['key']==key),None)
            if not r:raise Blocked('candidate_not_registered')
            if r.get('access_denied'):raise Blocked('access_denied_no_retry')
            if r.get('explicit_use_restriction') or (r.get('restriction_review') or {}).get('explicit_use_restrictions_found'):raise Blocked('known_explicit_use_restriction')
            if r.get('status') in ('downloaded','inprogress','rejected','trashed'):raise Blocked('status_'+r['status'])
            if r.get('duplicate_of'):raise Blocked('known_content_duplicate')
            preview=r.get('preview',{});comparison=r.get('content_comparison',{})
            if preview.get('result')!='relevant_target_confirmed' or not preview.get('evidence') or not preview.get('target_time_range'):raise Blocked('actual_target_preview_required')
            for phase in ('standing','bottom'):
                seen=(preview.get('visibility') or {}).get(phase,{})
                if not all(seen.get(k) is True for k in ('feet_visible','knees_visible','trunk_visible')) or not seen.get('evidence'):raise Blocked('target_phase_visibility_evidence_required_'+phase)
            constraints=preview.get('constraint_review') or {}
            if constraints.get('ordinary_unloaded_unsupported') is not True or not constraints.get('evidence') or any(constraints.get(k) is not False for k in ('wall_constraint','box_support','hand_support','external_loading')):raise Blocked('ordinary_unconstrained_target_evidence_required')
            if not comparison.get('compared_against_inventory') or not comparison.get('evidence') or comparison.get('result')!='no_match_found':raise Blocked('content_comparison_required')
            if target.exists() and not (resume and r.get('status')=='failed' and r.get('failure_kind')=='transient' and r.get('partial_path')==str(target)):raise Blocked('existing_file_not_overwritten')
            if r.get('status')=='failed' and not (resume and r.get('failure_kind')=='transient'):raise Blocked('failed_requires_explicit_transient_resume')
            if expected_bytes<=0 or shutil.disk_usage(target.parent).free<expected_bytes+min_free_bytes:raise Blocked('insufficient_storage')
            token=uuid.uuid4().hex;r.update(status='inprogress',reservation=token,worker_pid=os.getpid(),local_path=str(target),updated_at=now());return token
    def finish(self,value,token,verification):
        key,_=canonical(value)
        with self.transaction() as rows:
            r=next(r for r in rows if r['key']==key)
            if r.get('reservation')!=token or r['status']!='inprogress':raise Blocked('reservation_mismatch')
            if not all(verification.get(k) for k in ('decode_ok','audio_ok','duration_complete','saved_context_verified','sha256')):raise Blocked('saved_media_verification_incomplete')
            if any(x['key']!=key and x.get('sha256')==verification['sha256'] for x in rows):r.update(status='rejected',duplicate_of=next(x['key'] for x in rows if x['key']!=key and x.get('sha256')==verification['sha256']),reason='identical_saved_content');return
            r.update(verification,status='downloaded',updated_at=now(),inventory_publication='pending_collection_manifest_successor')
    def fail(self,value,token,kind,reason,partial_path=None):
        key,_=canonical(value)
        with self.transaction() as rows:
            r=next(r for r in rows if r['key']==key)
            if r.get('reservation')!=token:raise Blocked('reservation_mismatch')
            r.update(status='failed',failure_kind=kind,access_denied=kind=='access_denied',reason=reason,partial_path=partial_path,updated_at=now())
def migrate(base):
    base=pathlib.Path(base);reg=Registry(base/'acquisition-registry.json');latest=json.loads((base/'LATEST.json').read_text());manifest=json.loads((base/latest['collection_manifest']).read_text())
    for e in manifest['entries']:
        sid=e['source_id'];url=e.get('url') or ('https://www.dvidshub.net/video/'+sid if sid.isdigit() else 'https://www.youtube.com/watch?v='+sid if re.fullmatch(r'[A-Za-z0-9_-]{11}',sid) else 'https://local-source.invalid/'+sid)
        status='trashed' if e.get('count_as_stored_recording') is False or str(e.get('storage_status','')).startswith('permanently_deleted') else 'downloaded'
        reg.add(dict(e,url=url,status=status,inventory_manifest=latest['collection_manifest'],source_family=e.get('source_family'),exercise_context=e.get('context') or e.get('visual_disposition') or e.get('training_admission'),preview={'result':'historical_saved_media_review','evidence':e.get('visual_check')},reason=e.get('training_admission'),local_path=e.get('video_path') or e.get('local_path'),rights_metadata={'license':e.get('license'),'rights_status':e.get('rights_status'),'informational_not_gate':True},content_fingerprint=e.get('content_dedup_receipts'),duplicate_of=e.get('duplicate_of'),audio=e.get('streams'),duration=e.get('duration_seconds') or e.get('duration')))
    for e in manifest.get('candidate_queue',[])+manifest.get('candidate_dispositions',[]):
        if not (e.get('url') or e.get('source_id')):continue
        state=' '.join(str(e.get(x,'')) for x in ('state','reason','outcome'));denied=bool(re.search(r'403|denied|rate.limit|login.required|login_interstitial',state,re.I))
        rejected=bool(re.search(r'reject|wrong|weighted|lying|deadlift|chair|no clear|insufficient|deferred',state,re.I))
        reg.add(dict(e,status='failed' if denied else 'rejected' if rejected else 'candidate',access_denied=denied,reason=state,inventory_manifest=latest['collection_manifest']))
    for url,reason in [('https://www.instagram.com/reel/DB4QgKQyUau/','prior audience access denial; no retry'),('https://vimeo.com/590266423','prior login requirement; no retry'),('https://data.mendeley.com/datasets/kgbb3yn47p/3','Pi403; no retry'),('https://data.mendeley.com/public-files/datasets/kgbb3yn47p/files/2499db21-0988-42a4-b068-0e79a8a3c51a/file_downloaded','Pi403; no retry')]:reg.add(dict(url=url,status='failed',access_denied=True,reason=reason))
    receipt=base/'recoverable-cleanup-partial-receipt.json'
    if receipt.exists():
        t=json.load(open(receipt));key='local-partial:'+t['original_path']
        with reg.transaction() as rows:
            if not any(r['key']==key for r in rows):rows.append(dict(key=key,canonical_url=None,source_id='VsOpvBmVOv0',status='trashed',local_path=t['original_path'],trash_path=t['trash_file'],sha256=t['sha256'],bytes=t['bytes'],reason='superseded invalid partial; complete source separately downloaded',created_at=now(),updated_at=now()))
    return reg
if __name__=='__main__':
    import sys,collections
    reg=migrate(sys.argv[1] if len(sys.argv)>1 else pathlib.Path(__file__).parent)
    with reg.transaction() as rows:print(json.dumps({'records':len(rows),'statuses':dict(collections.Counter(r['status'] for r in rows)),'access_denied':sum(bool(r.get('access_denied')) for r in rows)},indent=2))
