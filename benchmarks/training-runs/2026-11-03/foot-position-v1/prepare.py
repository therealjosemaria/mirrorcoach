"""Bind the authorized Pi foot fallback and existing normal-context contrasts."""
import json,hashlib,tarfile,copy
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent;A=Path('/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100');P=A/'focused-foot-fallback-delivery/packet.json';assert hashlib.sha256(P.read_bytes()).hexdigest()=='1282fd750e230562af997b2d494c4291b8cd4967c1fec100ba8ac3f58b7266c1';p=json.loads(P.read_text());v2=json.loads((A/'checked-b-v2-delivery/packet.json').read_text());authority=json.load(open('/Users/josemosciaro/meta_pt/benchmarks/training-runs/2026-11-03/family-split-v4.json'));roles={x['source_id']:x for x in authority['roles']};DEV={'9jzO-mRvLok','P-yaD24bUE8','zhGVm7IBPuY'};blobs={};rows=[]
for archive in [next((A/'focused-foot-fallback-delivery').glob('*.tar')),A/'checked-b-v2-delivery/checked-training-frame-bundle.tar']:
 with tarfile.open(archive) as t:
  for m in t.getmembers():
   assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
   if m.name.endswith('.jpg'):
    b=t.extractfile(m).read();blobs[hashlib.sha256(b).hexdigest()]=b

def bind(u,ident,intent,cue,split=None):
 r=copy.deepcopy(u);r['id']=ident;r['experiment_split']=split or ('development' if r['source_id'] in DEV else 'train');r['requested_intent']=intent;r['expected_cue']=cue;r['expected_activity']={'standing_setup':'standing','squat_hold':'hold','squat_transition':'transition'}.get(r['target']['activity'],r['target']['activity']);role=roles[r['source_id']];assert role['assigned_role']=='training_pool' and role['source_family_id']==r['family'] and role['sha256']==r['source_sha256'];r['input_kind']='checked_frames';r['checked_frames']=[]
 for i,f in enumerate(r['training_input']['frames']):
  b=blobs[f['sha256']];dest=R/'frames'/r['unit_id']/(str(i)+'.jpg');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);assert hashlib.sha256(dest.read_bytes()).hexdigest()==f['sha256'];r['checked_frames'].append(dict(path=str(dest),sha256=f['sha256'],source_time=f['source_pts_seconds'],section_time=f['section_pts_seconds']))
 if r['source_id']=='MdUaeVJGyR0':r['intended_person']='single person in gray top and red trousers'
 rows.append(r)
for u in p['units']:
 intent='foot_setup' if u['target']['activity']=='standing_setup' else 'foot_coaching';bind(u,u['unit_id'],intent,u['target']['cue'])
# Three already reviewed motion/hold ranges reuse same-source earlier stance criteria.
# These are explicit source-to-demonstration alignments,not invented observed faults.
for name,sourceid,cue in [('welift-knee-direction','B1-PSPaVhFs','Keep your feet in that wider stance, with toes turned outward.'),('washington-knee-direction','MdUaeVJGyR0','Keep your feet under your shoulders as you squat.'),('hawkes-knees-back','oN0mB5oLXHY','Maintain your established foot placement during the hold.')]:
 u=copy.deepcopy(next(x for x in v2['units'] if x['unit_id']==name));foot=next(x for x in p['units'] if x['source_id']==sourceid);u['foot_source_instruction_evidence']=foot.get('supports',foot.get('instruction_evidence'));u['cross_time_alignment']='Earlier same-source foot setup instruction applies to the reviewed normal demonstration/hold;maintenance paraphrase,not a quote or a current-error label.';bind(u,'foot-maintenance-'+name,'foot_coaching',cue,'train')
for sourceid in ['AjS8ibRzTiU','MdUaeVJGyR0','aUpuffoGm_A','9jzO-mRvLok','P-yaD24bUE8','zhGVm7IBPuY']:
 u=next(x for x in p['units'] if x['source_id']==sourceid and x['target']['activity']=='standing_setup');bind(u,'no-setup-request-'+u['unit_id'],'foot_coaching',None)
old={x['id']:x for x in json.loads((W/'activity_training_2026-11-02/split.json').read_text())}
for ident in ['551837-2-6','FoQzGbnn9Cg-0-4']:
 e=old[ident];v=roles[e['source_id']];assert v['assigned_role']=='training_pool' and v['sha256']==e['source_video_sha256'];path=W/'activity_training_2026-11-02/input-cache'/(ident+'.mp4');rows.append(dict(id='foot-contrast-'+ident,unit_id='foot-contrast-'+ident,source_id=e['source_id'],source_sha256=e['source_video_sha256'],family=e['source_family'],experiment_split='train',requested_intent='foot_setup' if ident.startswith('FoQ') else 'foot_coaching',expected_activity='insufficient_view' if ident.startswith('FoQ') else 'standing',expected_cue=None,input_kind='legacy_cache',cache_path=str(path),cache_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),visual_window_source_seconds=e['source_window_seconds'],intended_person='foreground demonstrator',reason='Feet not visible' if ident.startswith('FoQ') else 'Standalone standing without explicit setuprequest'))
train=[x for x in rows if x['experiment_split']=='train'];dev=[x for x in rows if x['experiment_split']=='development'];assert len(train)==14 and len(dev)==7;tg={roles[x['source_id']].get('known_related_component_id',x['family']) for x in train};dg={roles[x['source_id']].get('known_related_component_id',x['family']) for x in dev};assert not tg&dg
(R/'examples-v1.json').write_text(json.dumps(rows,indent=2)+'\n');split=dict(training_rows=14,training_positive_cues=9,training_nocue=5,training_distinct_windows=11,training_families=7,training_activity_counts={k:sum(x['expected_activity']==k for x in train) for k in ['standing','squat','hold','transition','insufficient_view']},development_rows=7,development_distinct_windows=4,development_positive=4,development_nocue=3,development_families=3,development_source_ids=sorted(DEV),development_exposure='Fitexcludedfromthisrun;UCLAreusedbackpilotdevelopment,notpristinefinaltest;allglobaltrainingpool.152notfitonthesefamilies.',examples_sha256=hashlib.sha256((R/'examples-v1.json').read_bytes()).hexdigest(),packet_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),authority_sha256=p['source_split_sha256'],cross_time_alignment_count=3,no_new_acquired_videos=True,training_language='Englishonly',pressure_targets=0,nonfootcuetargets=0)
(R/'split-v1.json').write_text(json.dumps(split,indent=2)+'\n');print(json.dumps(split,indent=2))
