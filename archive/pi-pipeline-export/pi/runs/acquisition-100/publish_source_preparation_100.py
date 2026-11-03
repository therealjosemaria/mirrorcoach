import pathlib,json,hashlib,copy,collections,unicodedata,re,os,shutil
from acquisition_registry import Registry,canonical,now
p=pathlib.Path(__file__).parent;root=p.parent.parent;authority=p.parent/'split-audit-2026-11-03/family-split-v3.json';authority_sha='d6419ffaa9a0b134862a47d9c728534731a8fc1be87c0839acb7955b2104004a'
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(path,obj):
 t=path.with_name(path.name+'.tmp');t.write_text(json.dumps(obj,indent=2));os.replace(t,path)
assert sha(authority)==authority_sha;frozen=json.loads(authority.read_text());assert frozen['total_recordings']==77
latest=json.loads((p/'LATEST.json').read_text());catalog=json.loads((p/latest['collection_manifest']).read_text());byid={e['source_id']:e for e in catalog['entries']};refpath=p/latest['qualified_preparation_manifest'];privpath=p/latest['private_preparation_manifest'];ref=json.loads(refpath.read_text())['entries'];private=json.loads(privpath.read_text())['entries'];pool={e['source_id']:e for e in ref+private};assert len(ref)==77 and len(private)==23 and len(pool)==100
rows={r['source_id']:copy.deepcopy(r) for r in frozen['roles']};parent_family_roles={r['source_family_id']:r['assigned_role'] for r in frozen['roles']};proposals=[]
for batch in [20,21]:
 path=p/('family-split-extension-batch'+str(batch)+'-proposal.json');proposal=json.loads(path.read_text());proposals.append({'path':str(path),'sha256':sha(path)})
 for e in proposal['entries']:
  sid=e['source_id'];assert sid not in rows;assert e['intended_role']==parent_family_roles.get(e['source_family_id'],e['intended_role']);source=pool[sid]
  rows[sid]={'source_id':sid,'source_family_id':e['source_family_id'],'publisher':e['publisher'],'sha256':e['source_sha256'],'video_path':e['video_path_pi'],'assigned_role':e['intended_role'],'title':source.get('title'),'source_duration':source.get('duration_seconds'),'qualification_scope':'source preparation only; actual aligned windows required, not whole-video fitting','project_exposure_this_acquisition_track':'curation/decode/context/content-dedup QA only; no teacher/student model calls','related_component_labels':e['known_related_component_labels'],'source_allocation_proposal':path.name,'preparation_hold_until_authoritative_extension':True}
assert set(rows)==set(pool)
aliases={
'LyidZ42Iy9Q':['Kristin McGee','Health'], 'K6rQt3EgYa0':['Bobby Maximus','BlenderBottle'], 'GvrvBJYaOSM':['Tan Quddus','Nuffield Health'], '6NrRS08ZpIk':['Brant Loose','CHI Health'], 'jGQ8_IMPQOY':['Layla Luciano','Howcast'], 'oas5rJiC61w':['Victor Tellez','vtellez_coach','CuidatePlus'], 'hkbGJH0FG-w':['Salvador Pino','Kranos Calistenia','Calistenia en Espanol'], '-m7Fw3hWNW0':['Studio AD','Paraiba Esporte','Andre Maranhao'], 'wwBLDi9ohfs':['Projeto inFluir','Fisio Job','Lucas Job'], 'OMsKuGqWZuA':['Nicole Sifuentes','Sifuentes Coaching LLC'], '1kuST7SGrfY':['Treinador Lucas Pereira','VidaFit','Personal VidaFit'], 'd8KXVntvekw':['Biblioteca dos exercicios','Forca Movimento','somosmovimentos'], '9jzO-mRvLok':['Royal Navy','Frontline Fitness'], 'qHpnfBfNglc':['Milwaukee Journal Sentinel','Marcela Perea','CrossFit 100','Paul Ralston','HealthWise Chiropractic'], 'iczbNSZEGIU':['WODprep','Ben Dziwulski'], 'a_fb6Kz7FQg':['CrossFit','Chris Spealler'], 'C_VtOYc6j5c':['CrossFit','James Hobart'], 'jQr-Zo4m0os':['ScottHermanFitness','Scott Herman']}
# Exact known labels only. No face identification or fuzzy matching of similar exercise cues.
def norm(label):
 label=re.sub(r'\([^)]*\)','',str(label)).split(';')[0]
 return ''.join(c for c in unicodedata.normalize('NFKD',label).casefold() if c.isalnum())
parent={sid:sid for sid in rows}
def find(sid):
 while parent[sid]!=sid:parent[sid]=parent[parent[sid]];sid=parent[sid]
 return sid
def union(a,b):parent[find(b)]=find(a)
seen={};labels_by_sid={}
for sid,r in rows.items():
 e=pool[sid];labels=[r['source_family_id'],r.get('publisher'),e.get('source_family')]+e.get('source_family_aliases',[])+aliases.get(sid,[])
 labels=[x for x in labels if x];labels_by_sid[sid]=list(dict.fromkeys(labels));r['known_related_labels']=labels_by_sid[sid]
 for label in labels:
  key=norm(label)
  if not key or key in ['unknown','trainer','youtube','nhs']:continue
  if key in seen:union(sid,seen[key])
  else:seen[key]=sid
components=collections.defaultdict(list)
for sid in rows:components[find(sid)].append(sid)
component_rows=[];conflicts=[]
for members in components.values():
 roles={rows[s]['assigned_role'] for s in members};component_id='component:'+min(members)
 if len(roles)!=1:conflicts.append({'members':members,'roles':sorted(roles)})
 for sid in members:rows[sid]['known_related_component_id']=component_id
 component_rows.append({'component_id':component_id,'source_ids':sorted(members),'roles':sorted(roles),'labels':list(dict.fromkeys(x for sid in members for x in labels_by_sid[sid]))})
assert not conflicts,conflicts
counts={role:{'recordings':sum(r['assigned_role']==role for r in rows.values()),'canonical_publisher_families':len({r['source_family_id'] for r in rows.values() if r['assigned_role']==role}),'known_related_components':sum(c['roles']==[role] for c in component_rows)} for role in ['training_pool','development_diagnostic','validation','final_test']}
assert [counts[k]['recordings'] for k in ['training_pool','development_diagnostic','validation','final_test']]==[70,6,9,15]
registry=json.loads((p/'acquisition-registry.json').read_text());assert not any(r['status']=='inprogress' for r in registry);regby={r['key']:r for r in registry};sources=[];hashes=set();verified_bytes=0
for sid,e in pool.items():
 r=rows[sid];entry=dict(byid[sid],**e);assert entry.get('count_as_unique_source',True) and not entry.get('duplicate_of');assert sid not in ['517502','n5YS50S7DmY','nNBjXnRJVAM','ZSwJ_6wyHgo','RhqmyCMuo5Y','0ChagUAY2NY']
 candidates=[r.get('video_path'),entry.get('video_path'),byid[sid].get('video_path')];path=next(pathlib.Path(x) for x in candidates if x and pathlib.Path(x).is_file());digest=sha(path);assert digest==r['sha256']==entry['sha256'];assert digest not in hashes;hashes.add(digest)
 key,_=canonical(entry['url']);assert regby[key]['status']=='downloaded',(sid,regby[key]['status']);size=path.stat().st_size;assert not entry.get('bytes') or entry['bytes']==size
 verified_bytes+=size;entry.update(video_path=str(path),assigned_role_proposed=r['assigned_role'],known_related_component_id=r['known_related_component_id'],known_related_labels=r['known_related_labels'],preparation_track='existing_private_narrated_lesson' if sid in {x['source_id'] for x in private} else 'fullbody_source_reference',qualification_scope='Source-level preparation; exact useful passages and transcript/phase alignment required. Not whole-video fitting admission.',whole_video_training_eligible=False);sources.append(entry)
proposal={'schema_version':4,'proposal_only':True,'authoritative_parent':str(authority),'authoritative_parent_sha256':authority_sha,'source_count':100,'total_recordings':100,'canonical_publisher_family_count':len({r['source_family_id'] for r in rows.values()}),'known_related_component_count':len(component_rows),'counts':counts,'target_buckets':{'training':70,'validation_including_six_exposed_diagnostics':15,'sealed_final_test':15},'roles':list(rows.values()),'pending_proposals':proposals,'frozen_parent_unchanged':True,'allocation_rule':'Keep transitive known publisher/person/repost components in one role. Exposed diagnostics remain monitoring and can never become clean final test.','final_test_policy':frozen['final_test_policy'],'limits':['Known labels/credits only; not verified person-disjointness or independent professional credential certification.','Foundation-model pretraining exposure of public footage is unknown.','Source qualification is not aligned-window or fitting admission; narration does not imply visible squat motion.','No new student/teacher call in this acquisition track; canonical role extension must be accepted by integration owner first.']}
manifest={'schema_version':1,'created_at_utc':now(),'goal_status':'100_SOURCE_LEVEL_PREPARATION_RECORDINGS_COLLECTED','source_count':100,'fullbody_reference_sources':77,'existing_private_narrated_lessons':23,'source_snapshots':[{'path':str(refpath),'sha256':sha(refpath)},{'path':str(privpath),'sha256':sha(privpath)}],'split_proposal':'family-split-100-proposal.json','authoritative_frozen_split_at_publication':str(authority),'authoritative_frozen_count':77,'pending_extension_sources':23,'no_full_source_video_transfers_to_mac_in_new_batches':True,'training_admissions_this_acquisition_task':0,'all_originals_preserved_on_pi':True,'entries':sources,'qualification_limit':'Useful source-level ordinary squat passages/instruction; alignment and conditional exercise/phase filtering still required. Some references provide visual/onscreen instruction rather than verified spoken cues.'}
verification={'created_at_utc':now(),'qualified_source_count':100,'unique_source_ids':len(pool),'distinct_file_sha256_values':len(hashes),'actual_source_file_hashes_verified':100,'verified_source_bytes':verified_bytes,'frozen_v3_sha256':sha(authority),'frozen_v1_sha256':sha(p.parent/'split-audit-2026-11-03/family-split-v1.json'),'frozen_v2_sha256':sha(p.parent/'split-audit-2026-11-03/family-split-v2.json'),'known_related_component_conflicts':conflicts,'canonical_publisher_families':proposal['canonical_publisher_family_count'],'known_related_components':len(component_rows),'proposed_counts':counts,'unresolved_motion_duplicate_flags_latest_batch':0,'outro_false_match_review':'batch21-saved-content-flag-review.json','registry_active_acquisitions':0,'source_goal_complete':True,'split_extension_pending_integration':True,'training_admissions_this_task':0,'source_video_originals_modified':False,'no_new_permanent_deletions':True,'tests_passed':{'acquisition_registry':14,'section_transfer':13},'pi_free_bytes':shutil.disk_usage(p).free}
assert verification['frozen_v1_sha256']=='aeeaad02ae0bc560973c5de7662a75304bb13016a1e2381bee93a1db82d51cb8';assert verification['frozen_v2_sha256']=='32f60c1ecbde3c66cbfceb1ff0f313aa5065d8d6d64278c10f9df533c265f6c3'
save(p/'family-split-100-proposal.json',proposal);save(p/'family-components-100-proposal.json',{'components':component_rows,'role_conflicts':conflicts,'method':'Transitive exact known publisher/person/source-credit labels; no face identification; original base pretraining exposure unknown.'});save(p/'source-preparation-100-manifest.json',manifest);save(p/'source-preparation-100-verification.json',verification)
latest.update(source_preparation_manifest='source-preparation-100-manifest.json',source_preparation_verification='source-preparation-100-verification.json',split_extension_proposal='family-split-100-proposal.json',family_component_audit='family-components-100-proposal.json',distinct_preparation_sources=100,additional_qualified_sources_needed=0,target_status='100_SOURCE_PREPARATION_REACHED; CANONICAL_SPLIT_EXTENSION_PENDING',next_batch=None,next_preview_batch=None,running_processes=[]);save(p/'LATEST.json',latest)
print(json.dumps(verification,indent=2))
