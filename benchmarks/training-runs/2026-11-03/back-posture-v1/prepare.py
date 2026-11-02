"""Bind existing Pi-reviewed back frames;no source decoding,ASR,or training."""
from pathlib import Path
import json,tarfile,hashlib,copy
R=Path(__file__).resolve().parent;W=R.parent;A=Path('/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100')
P=A/'focused-back-delivery/packet.json';assert hashlib.sha256(P.read_bytes()).hexdigest()=='af229febe3dd3199ca4d393e95a90dafbfd2f0c5d3683bdff66c13e01b1ca4ba';focus=json.loads(P.read_text());v2=json.loads((A/'checked-b-v2-delivery/packet.json').read_text());v1=json.loads((W/'primary_cue_training_2026-11-03/packet-v1/packet.json').read_text());AUTH=Path('/Users/josemosciaro/meta_pt/benchmarks/training-runs/2026-11-03/family-split-v4.json');assert hashlib.sha256(AUTH.read_bytes()).hexdigest()==focus['source_split_sha256'];roles={x['source_id']:x for x in json.loads(AUTH.read_text())['roles']}
blobs={}
for archive in [A/'focused-back-delivery/checked-back-only-frame-bundle.tar',A/'checked-b-v2-delivery/checked-training-frame-bundle.tar']:
 with tarfile.open(archive) as t:
  for m in t.getmembers():
   assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
   if m.name.endswith('.jpg'):
    b=t.extractfile(m).read();blobs[hashlib.sha256(b).hexdigest()]=b
rows=[]
def bind(u,split,intent,cue,ident=None):
 r=copy.deepcopy(u);r['id']=ident or r['unit_id'];r['experiment_split']=split;r['requested_intent']=intent;r['expected_cue']=cue;r['expected_activity']={'squat_transition':'transition','squat_hold':'hold','standing_setup':'standing'}.get(r['target']['activity'],r['target']['activity']);role=roles[r['source_id']];assert role['assigned_role']=='training_pool' and role['source_family_id']==r['family'] and role['sha256']==r['source_sha256'];r['input_kind']='checked_frames';r['checked_frames']=[]
 for i,f in enumerate(r['training_input']['frames']):
  dest=R/'frames'/r['unit_id']/(str(i)+'.jpg');dest.parent.mkdir(parents=True,exist_ok=True)
  if f['sha256'] in blobs:dest.write_bytes(blobs[f['sha256']])
  elif r['unit_id']=='emily-standing-stance':dest=W/'primary_cue_training_2026-11-03/packet-v1/frames/emily-standing-stance'/(str(i)+'.jpg')
  else:raise ValueError(('Missingcheckedframe',r['id']))
  assert hashlib.sha256(dest.read_bytes()).hexdigest()==f['sha256'];r['checked_frames'].append(dict(path=str(dest),sha256=f['sha256'],source_time=f['source_pts_seconds'],section_time=f['section_pts_seconds']))
 if r['source_id']=='MdUaeVJGyR0':r['intended_person']='single person in gray top and red trousers'
 rows.append(r)
DEV={'zhGVm7IBPuY','Lk7l09-m1LU','oN0mB5oLXHY'}
for u in focus['units']:
 intent='back_setup' if u['target']['activity']=='standing_setup' else 'back_coaching'
 bind(u,'development' if u['source_id'] in DEV else 'train',intent,u['target']['cue'])
# Ordinary unrequested standing:contrasts are normal contexts,not bad form.
for ident in ['ucla-stance','hawkes-stance','seric-stance-translated']:
 u=next(x for x in v2['units'] if x['unit_id']==ident);bind(u,'development' if u['source_id'] in DEV else 'train','back_coaching',None,'contrast-'+ident)
u=next(x for x in v1['units'] if x['unit_id']=='emily-standing-stance');bind(u,'train','back_coaching',None,'contrast-emily-standing')
u=next(x for x in focus['units'] if x['source_id']=='MdUaeVJGyR0');bind(u,'train','back_coaching',None,'contrast-washington-standing-no-setup-request')
# Reuse unchanged previous cached inputs,not full source video preprocessing.
old={x['id']:x for x in json.loads((W/'activity_training_2026-11-02/split.json').read_text())}
for ident in ['551837-2-6','FoQzGbnn9Cg-0-4']:
 e=old[ident];role=roles[e['source_id']];assert role['assigned_role']=='training_pool' and role['source_family_id']==e['source_family'] and role['sha256']==e['source_video_sha256'];path=W/'activity_training_2026-11-02/input-cache'/(ident+'.mp4');rows.append(dict(id='contrast-'+ident,unit_id='contrast-'+ident,source_id=e['source_id'],source_sha256=e['source_video_sha256'],family=e['source_family'],experiment_split='train',requested_intent='back_setup' if ident.startswith('FoQ') else 'back_coaching',expected_activity='insufficient_view' if ident.startswith('FoQ') else 'standing',expected_cue=None,input_kind='legacy_cache',cache_path=str(path),cache_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),visual_window_source_seconds=e['source_window_seconds'],intended_person='foreground demonstrator',reason='Upper-body close view lacks full torso reference' if ident.startswith('FoQ') else 'Standaloneuprightinstruction,no squat/hold or explicit backsetuprequest'))
train=[x for x in rows if x['experiment_split']=='train'];dev=[x for x in rows if x['experiment_split']=='development'];assert len(train)==9 and len(dev)==5;assert not({x['family'] for x in train}&{x['family'] for x in dev});assert all(x['source_id'] not in DEV for x in train)
(R/'examples-v1.json').write_text(json.dumps(rows,indent=2)+'\n');split=dict(training_rows=9,training_positive_cues=4,training_nocue=5,training_distinct_windows=8,training_families=6,development_rows=5,development_positive_cues=3,development_nocue=2,development_families=3,development_source_ids=sorted(DEV),global_roles='Allglobaltrainingpool;localpilotfit/devsplitonly,nofinaltestchanges',exposure='UCLA/Canberra/Hawkesabsentfrom152fit;preparedmetadatareviewedbutnotusedinthisfit;notpristinefinaltest.',target_scope='Back/trunkonly;source-backedaffirmativeinstruction,notrounded-spineclassifier',counts_are_not_source_acquisition= True,examples_sha256=hashlib.sha256((R/'examples-v1.json').read_bytes()).hexdigest(),packet_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),authority_sha256=focus['source_split_sha256'])
(R/'split-v1.json').write_text(json.dumps(split,indent=2)+'\n');print(json.dumps(split,indent=2))
