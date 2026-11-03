"""Append-only Pi backup, no deletion; SHA validation of every copied run file."""
import pathlib,json,hashlib,subprocess,datetime
r=pathlib.Path(__file__).resolve().parent
status=json.loads((r/'recovery-run-02/status.json').read_text());assert status['status']=='succeeded'
rows=[]
for p in sorted(r.rglob('*')):
 if p.is_file() and p.name not in {'pi-backup-receipt.json','backup-manifest.json'}:
  rows.append(dict(relative=str(p.relative_to(r)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(r/'backup-manifest.json').write_text(json.dumps(rows,indent=2))
host='jmos0905@100.64.230.61';dest='/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/activity-training-2026-11-02'
subprocess.run(['rsync','-a',str(r)+'/',host+':'+dest+'/'],check=True)
code='''import pathlib,json,hashlib
r=pathlib.Path(%r);rows=json.loads((r/'backup-manifest.json').read_text())
for e in rows:
 p=r/e['relative'];assert p.stat().st_size==e['bytes'];assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],e['relative']
print(json.dumps(dict(status='verified',files=len(rows),bytes=sum(e['bytes'] for e in rows),destination=str(r))))
'''%dest
out=subprocess.check_output(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10',host,'python3 -'],input=code,text=True)
receipt=json.loads(out);receipt['verified_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(r/'pi-backup-receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
