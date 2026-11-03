import pathlib,subprocess,json,hashlib,datetime,urllib.parse
p=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/acquisition-100')
probe=p/'trash-restore-probe.txt';assert not probe.exists();probe.write_text('Recovery verification for authorized acquisition cleanup; retain this tiny evidence file.\n')
subprocess.run(['gio','trash',str(probe)],check=True,capture_output=True)
trash=pathlib.Path.home()/'.local/share/Trash';info=trash/'info'/(probe.name+'.trashinfo');saved=trash/'files'/probe.name
assert saved.exists() and info.exists();assert str(probe) in urllib.parse.unquote(info.read_text())
subprocess.run(['gio','trash','--restore','trash:///'+urllib.parse.quote(probe.name)],check=True,capture_output=True)
assert probe.exists() and not saved.exists()
r=json.load(open(p/'VsOpvBmVOv0.one-transient-retry-receipt.json'));partial=pathlib.Path(r['partial_preserved']);complete=pathlib.Path(r['target'])
assert r['decode_ok'] and r['duration_complete'];assert hashlib.sha256(complete.read_bytes()).hexdigest()==r['sha256']
assert partial.exists() and partial.stat().st_size==17825840
assert not subprocess.run(['pgrep','-x','ffmpeg'],capture_output=True).stdout.strip()
before=partial.stat().st_size;digest=hashlib.sha256(partial.read_bytes()).hexdigest()
subprocess.run(['gio','trash',str(partial)],check=True,capture_output=True)
saved=trash/'files'/partial.name;info=trash/'info'/(partial.name+'.trashinfo')
assert not partial.exists() and saved.exists() and info.exists();assert hashlib.sha256(saved.read_bytes()).hexdigest()==digest
out={'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'items_moved_to_normal_recoverable_trash':1,'bytes':before,'original_path':str(partial),'trash_file':str(saved),'trash_info':str(info),'sha256':digest,'normal_restore_test_passed':True,'restore_command':['gio','trash','--restore','trash:///'+urllib.parse.quote(partial.name)],'disk_bytes_freed_by_same_filesystem_trash':0,'permanent_deletion':False,'complete_TUTO_protected':str(complete),'inventory_counts_unchanged':True,'remaining_candidates_await_training_worker_confirmation':[{'source_id':'nNBjXnRJVAM','bytes':1074575},{'source_id':'ZSwJ_6wyHgo','bytes':3850690},{'source_id':'RhqmyCMuo5Y','bytes':14167402},{'source_id':'0ChagUAY2NY','bytes':24358209}],'protected_frozen_duplicate':'517502 remains protected because frozen evaluation family; coordinate before moving','reference_scan':'No hits for four candidate IDs or partial basename outside acquisition bookkeeping in runs JSON/JSONL/CSV/MD files <=4MB. Not a substitute for training-worker coordination.'}
(p/'recoverable-cleanup-partial-receipt.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
