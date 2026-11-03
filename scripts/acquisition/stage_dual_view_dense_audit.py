"""Pi-only source-frame QA previews; no paired training payloads."""
import hashlib, importlib.util, json, pathlib, subprocess
R=pathlib.Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt'); A=R/'runs/acquisition-100'; O=R/'runs/pi-preprocessing-b-2026-11-02'
D=O/'back-dual-view-feasibility-v1/dense';D.mkdir(exist_ok=True)
sp=R/'runs/split-audit-2026-11-03/family-split-v4.json'
assert hashlib.sha256(sp.read_bytes()).hexdigest()=='d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
roles={r['source_id']:r for r in json.loads(sp.read_text())['roles']}
spec=importlib.util.spec_from_file_location('sec',A/'pi_section_transfer_b.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
inv=json.loads((D.parent/'inventory.json').read_text()); jobs=[(u['unit_id'],u['source_id'],*u['visual_window_source_seconds']) for u in inv['units'] if u['status']=='paired_feasible_at_reviewed_frames' and 'canberra' not in u['unit_id']]
jobs += [('ucla-front-recut','zhGVm7IBPuY',35.4,38.5),('hawkes-front-recut','oN0mB5oLXHY',51.6,54.0),('hawkes-side-recut','oN0mB5oLXHY',57.8,59.18),('fitness-held-recut','d6JniqUD92Y',67.4,70.2),('hawkes-visibility-candidate','oN0mB5oLXHY',54.8,57.0)]
jobs += [('washington-intro-context','MdUaeVJGyR0',0.1,5),('emily-outro-context','AjS8ibRzTiU',164.2,168.2),('healthfx-intro-context','t_QsjDtqHN4',0.1,5),('scott-intro-context','jQr-Zo4m0os',12.8,20),('scott-outro-context','jQr-Zo4m0os',118,130)]
rows=[]
for name,sid,start,end in jobs:
 r=roles[sid];assert r['assigned_role']=='training_pool';src=pathlib.Path(r['video_path']);assert m.sha(src)==r['sha256']
 probe=m.probe(src);origin=float(probe['format'].get('start_time',0));pts=m.frame_pts(src);eligible=[i for i,t in enumerate(pts) if start<=t-origin<end];assert eligible
 inds=sorted(set(eligible[round(k*(len(eligible)-1)/47)] for k in range(48)))
 sel='+'.join(f'eq(n,{i})' for i in inds).replace(',',r'\,');path=D/(name+'.jpg')
 if not path.exists():subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-vf','select='+sel+',scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=6x8','-frames:v','1','-q:v','2','-n',str(path)],check=True)
 rows.append({'name':name,'source_id':sid,'family':r.get('family',r.get('publisher')),'source_sha256':r['sha256'],'source_video_path':str(src),'range':[start,end],'source_frame_indices':inds,'source_pts_seconds':[pts[i]-origin for i in inds],'native_video_stream':[{k:s.get(k) for k in ['width','height','avg_frame_rate']} for s in probe['streams'] if s.get('codec_type')=='video'],'preview_path':str(path),'preview_sha256':m.sha(path),'status':'audit_preview_only_not_training_admitted'})
 (D/'index.json').write_text(json.dumps({'split_sha256':m.sha(sp),'sampling_limit':'Up to48 exact decoded source frames per interval; not exhaustive continuous-frame proof.','jobs':rows},indent=2));print(name,len(inds),flush=True)
