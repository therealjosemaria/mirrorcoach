import pathlib,json,hashlib,os,collections
p=pathlib.Path(__file__).parent;latest=json.loads((p/'LATEST.json').read_text());d=json.loads((p/latest['collection_manifest']).read_text());q=json.loads((p/latest['qualified_preparation_manifest']).read_text());priv=json.loads((p/latest['private_preparation_manifest']).read_text());union={e['source_id'] for e in q['entries']+priv['entries']};assert len(union)==61
registry=json.loads((p/'acquisition-registry.json').read_text());assert not any(x['status']=='inprogress' for x in registry)
for sid in ['RoyfbpR5nmA','vE6z5hARhKs','oas5rJiC61w','aUpuffoGm_A']:
 r=next(x for x in registry if x['key']=='youtube:'+sid);assert r['status']=='downloaded' and r['preparation_hold_until_versioned_authority']
 e=next(x for x in d['entries'] if x['source_id']==sid);assert hashlib.sha256(pathlib.Path(e['video_path']).read_bytes()).hexdigest()==e['sha256']
latest.update(next_batch=None,next_preview_batch='batch18-preview-results.json',next_batch_state='preview_only_not_ready_for_download',research_candidate_queue='research-candidate-queue-v1.json',running_processes=[])
t=p/'LATEST.checkpoint.tmp';t.write_text(json.dumps(latest,indent=2));os.replace(t,p/'LATEST.json')
print(json.dumps({'stored':latest['stored_recordings'],'independent_inventory':latest['independent_inventory'],'preparation_sources':len(union),'remaining_to100':39,'new_source_hashes_verified':4,'running_acquisition_processes':0,'registry_records':len(registry),'registry_statuses':dict(collections.Counter(x['status'] for x in registry))},indent=2))
