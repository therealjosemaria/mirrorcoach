import pathlib,json,hashlib,os,datetime
from acquisition_registry import Registry,now
p=pathlib.Path(__file__).parent;latest=json.load(open(p/'LATEST.json'));d=json.load(open(p/latest['collection_manifest']));prep=json.load(open(p/latest['qualified_preparation_manifest']));private=json.load(open(p/latest['private_preparation_manifest']))
expected={'nNBjXnRJVAM':1074575,'ZSwJ_6wyHgo':3850690,'RhqmyCMuo5Y':14167402,'0ChagUAY2NY':24358209};protected={e['source_id'] for e in prep['entries']+private['entries']};assert not set(expected)&protected
ready=[]
for sid,size in expected.items():
 e=next(x for x in d['entries'] if x['source_id']==sid);f=p/(sid+'-480p.mp4');assert f==pathlib.Path(e['video_path']);assert not f.is_symlink() and f.is_file() and f.stat().st_size==size and f.stat().st_nlink==1
 assert e.get('sha256') and hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256']
 assert not e.get('training_eligible') and not e.get('reference_preparation_eligible')
 ready.append((sid,f,size,e['sha256'],f.stat().st_blocks*512))
paths={str(r[1]) for r in ready};active=[]
for proc in pathlib.Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 try:
  for fd in (proc/'fd').iterdir():
   try:
    if os.readlink(fd) in paths:active.append(str(fd))
   except OSError:pass
 except OSError:pass
assert not active,active
fs=os.statvfs(p);before=fs.f_bavail*fs.f_frsize;removed=[]
for sid,f,size,sha,allocated in ready:
 f.unlink();removed.append(dict(source_id=sid,path=str(f),bytes=size,sha256=sha,allocated_bytes=allocated))
os.sync();fs=os.statvfs(p);after=fs.f_bavail*fs.f_frsize
receipt=dict(time_utc=now(),authorization='User explicitly confirmed permanent deletion; parent conveyed completed training-worker dependency check for these exact4files',dependency_confirmation='No active training/evaluation/alignment references per training worker; historical bookkeeping preserved',permanently_deleted_items=4,logical_bytes_deleted=sum(x['bytes'] for x in removed),allocated_bytes_released=sum(x['allocated_bytes'] for x in removed),filesystem_available_delta_observed=after-before,files=removed,active_fd_references=active,other_files_removed=False)
def save(f,obj):
 t=f.with_name(f.name+'.tmp');t.write_text(json.dumps(obj,indent=2));os.replace(t,f)
save(p/'permanent-cleanup-four-receipt.json',receipt)
reg=Registry(p/'acquisition-registry.json')
with reg.transaction() as rows:
 for sid,f,size,sha,allocated in ready:
  r=next(x for x in rows if x['key']=='youtube:'+sid);r.update(status='trashed',permanently_deleted=True,permanent_deletion_receipt='permanent-cleanup-four-receipt.json',reason='confirmed wrong target context; user-authorized permanent deletion after training dependency clearance; do not automatically redownload',updated_at=now())
for e in d['entries']:
 if e['source_id'] in expected:e.update(storage_status='permanently_deleted_authorized_rubbish',count_as_stored_recording=False,count_toward_current_inventory=False,deletion_receipt=str(p/'permanent-cleanup-four-receipt.json'),deleted_at_utc=receipt['time_utc'],historical_source_record_preserved=True)
live=[e for e in d['entries'] if e.get('count_as_stored_recording',True)];stored=len(live);independent=sum(x.get('count_as_unique_source',True) for x in live);assert (stored,independent)==(69,68)
d.update(previous_manifest=latest['collection_manifest'],updated_at_utc=now(),stored_recording_rows_total=stored,historical_acquired_recording_rows=len(d['entries']),existing_unique_sources=independent,remaining_unique_source_target=100-independent,count_scope='69on-disk complete recordings/68source-ID-independent.73historical complete acquisitions include4deleted wrong-context tombstones. Known Marine duplicate preserved/frozen. Qualified18 and private23 unchanged.',counts_note='18source-preparation candidates including2frozen eval plus23additionalprivateprep=41distinctpreparation sources.100suitable target remains incomplete.4wrong-context media permanently removed with provenance preserved.')
save(p/'collection-manifest-v14.json',d);save(p.parent/'pi-acquisition-trial'/'collection-manifest-v14.json',d)
latest.update(collection_manifest='collection-manifest-v14.json',stored_recordings=stored,independent_inventory=independent,historical_complete_acquisitions=73,cleanup_receipt='permanent-cleanup-four-receipt.json');save(p/'LATEST.json',latest)
partial=json.load(open(p/'permanent-cleanup-partial-receipt.json'));receipt.update(current_on_disk_complete_recordings=stored,current_on_disk_independent_inventory=independent,historical_complete_acquisitions=73,qualified_preparation_candidates=18,private_preparation_additional_sources=23,total_cleanup_items=5,total_cleanup_logical_bytes=receipt['logical_bytes_deleted']+partial['logical_bytes_deleted'],total_cleanup_allocated_bytes_released=receipt['allocated_bytes_released']+partial['allocated_bytes_released'])
save(p/'permanent-cleanup-four-receipt.json',receipt);print(json.dumps(receipt,indent=2))
