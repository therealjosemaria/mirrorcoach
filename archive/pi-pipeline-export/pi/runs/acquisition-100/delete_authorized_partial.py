import pathlib,json,hashlib,os,datetime
p=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/acquisition-100')
r=json.load(open(p/'recoverable-cleanup-partial-receipt.json'));f=pathlib.Path(r['trash_file'])
assert f==pathlib.Path('/home/jmos0905/.local/share/Trash/files/VsOpvBmVOv0-max480p.mp4')
assert not f.is_symlink() and f.is_file() and f.stat().st_size==17825840
assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
complete=pathlib.Path(r['complete_TUTO_protected']);vr=json.load(open(p/'VsOpvBmVOv0.one-transient-retry-receipt.json'))
assert complete.is_file() and hashlib.sha256(complete.read_bytes()).hexdigest()==vr['sha256']
open_refs=[]
for proc in pathlib.Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 try:
  for fd in (proc/'fd').iterdir():
   try:
    if os.readlink(fd)==str(f):open_refs.append(str(fd))
   except OSError:pass
 except OSError:pass
assert not open_refs,open_refs
allocated=f.stat().st_blocks*512;fs=os.statvfs(f.parent);before=fs.f_bavail*fs.f_frsize
f.unlink();os.sync();fs=os.statvfs(f.parent);after=fs.f_bavail*fs.f_frsize
out={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authorization':'User explicitly authorized permanent deletion of identified acquisition rubbish after being told Trash does not free storage','permanently_deleted_items':1,'deleted_exact_path':str(f),'logical_bytes_deleted':17825840,'allocated_bytes_released':allocated,'filesystem_available_delta_observed':after-before,'sha256_before_delete':r['sha256'],'active_fd_references':open_refs,'complete_TUTO_verified_and_preserved':str(complete),'four_unsuitable_files':'Not removed; separate training-worker dependency confirmation still pending','metadata_and_registry_tombstones_preserved':True}
from acquisition_registry import Registry
reg=Registry(p/'acquisition-registry.json')
with reg.transaction() as rows:
 for x in rows:
  if x.get('trash_path')==str(f):x.update(permanently_deleted=True,permanent_deletion_receipt='permanent-cleanup-partial-receipt.json',updated_at=out['time_utc'],reason='authorized permanent removal of superseded invalid partial; do not redownload')
(p/'permanent-cleanup-partial-receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
