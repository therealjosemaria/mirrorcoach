import json,pathlib,collections
p=pathlib.Path(__file__).parent;records=[]
for path in sorted(p.glob('*discovery-*.json')):
 if path.name=='instagram-authorized-discovery.json':continue
 for line in path.read_text().splitlines():
  try:j=json.loads(line)
  except ValueError:continue
  if not isinstance(j,dict):continue
  query=j.get('original_url') or j.get('webpage_url')
  if not query:continue
  records.append({'artifact':path.name,'query':query,'platform':'YouTube public search','candidate_count':len(j.get('entries',[])),'examples':[{'source_id':x.get('id'),'publisher':x.get('channel'),'title':x.get('title')} for x in j.get('entries',[])[:5]]})
report={'method':'Public YouTube search via existing yt-dlp metadata search; review actual storyboards for ordinary free squat passages before download, registry URL/content checks, saved decode/audio/context and temporal checks afterward. Search result is a lead, not qualification or training admission.','instagram':'Existing normally signed-in Nunzi following dialog produced leads goliath_gg,_j.physique,martinaraskova_coach,jaredbuccii,coach_curtis_fitness,coach_joshmartin; no verified credentials or demonstrated relationship for the later YouTube families. Audience-restricted reel was not bypassed.','qualifications':'Channel/publisher labels and self-descriptions retained; professional credentials not independently verified; not clinical truth.','license_history':'Early public searches included a Creative Commons screen. User later removed open-license screening as a prerequisite; bodyweight-nonCC searches have no such gate. Existing license metadata retained without calling unknown cleared.','queries':records,'no_outreach_or_social_actions':True}
(p/'discovery-methods-and-source-trail.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'queries_recorded':len(records),'query_examples':[x['query'] for x in records[-6:]],'qualification_status':report['qualifications']},indent=2))
