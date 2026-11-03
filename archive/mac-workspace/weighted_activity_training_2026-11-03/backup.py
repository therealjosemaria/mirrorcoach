import pathlib,json,hashlib,subprocess,datetime
r=pathlib.Path(__file__).resolve().parent;assert json.loads((r/'experiment-run/status.json').read_text())['status']=='succeeded';rows=[]
for p in sorted(r.rglob('*')):
 if not p.is_file() or p.name in {'backup-manifest.json','pi-backup-receipt.json'}:continue
 if p.name=='.env' or p.suffix in {'.pem','.key'}:raise RuntimeError('Credential-bearingfileexcludedfrombackup;reviewrequired')
 rows.append(dict(relative=str(p.relative_to(r)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(r/'backup-manifest.json').write_text(json.dumps(rows,indent=2));dest='/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/weighted-activity-training-2026-11-03';host='jmos0905@100.64.230.61';print(json.dumps(dict(files=len(rows),bytes=sum(x['bytes'] for x in rows),source=str(r),destination=dest,payload='ownexperimentaladapter+optimizer,frozensegmenttargets,metrics,lineage,scripts;nooriginalvideos,baseweightsorcredentials')),flush=True)
subprocess.run(['rsync','-a',str(r)+'/',host+':'+dest+'/'],check=True)
code="""import pathlib,json,hashlib
r=pathlib.Path(%r);es=json.loads((r/'backup-manifest.json').read_text())
for e in es:
 p=r/e['relative'];assert p.stat().st_size==e['bytes'];assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],e['relative']
print(json.dumps(dict(status='verified',files=len(es),bytes=sum(e['bytes'] for e in es),destination=str(r))))
"""%dest
out=subprocess.check_output(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=10',host,'python3 -'],input=code,text=True);receipt=json.loads(out);receipt['verified_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(r/'pi-backup-receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
