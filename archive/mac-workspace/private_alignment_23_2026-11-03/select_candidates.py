import pathlib,json,sys,re,time,hashlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent;sys.path.insert(0,str(ROOT/'university_qwen_prep_2026-11-02/staging'));import mirrorcoach.transcript_prep as prep
prep.PROMPT_VERSION='transcript-led-ranges-v1';prep.SYSTEM+='\nThis is candidate-range selection only. Do not infer visual demonstration. For each record add relevance_score (0..3), relevance_reason, and candidate_segment_ids using ONLY supplied segment IDs. Do not invent timestamps. Retain explicitly selected hold/pulse/weighted/setup context and uncertainty. A narrated ideal does not establish a defect. Proposed movement intervals need subsequent local visual verification. Do not copy pressure ratios, injury or medical promises into coaching targets. Prefer specific actionable teaching, not generic slogans. Keep support short.'
entries=json.loads((R/'source-manifest-snapshot.json').read_text())['entries'];prior=[json.loads(x) for x in (R/'aligned-subset-v1.jsonl').read_text().splitlines()];done={e['source_id'] for e in prior};remaining=[e for e in entries if e['source_id'] not in done];reports=[];packets=[]
# All23aredevelopment-preparationcohort;previouspendingupstreamreservationsrecorded,notfittingpermission. Existingfrozenfamiliesexcluded.
allocation=dict(created_before_teacher_requests=True,role='development_preparation_only',families=sorted({e['source_family'] for e in entries}),mandatory_excluded_sources=['0KtrNQre5rQ','alMQkEhX0I8'],upstream_pending_split_values_preserved=True,not_claimed_unseen_evaluation=True,final_test='Lance sealed',scope='parent-authorized23lessonpreparation;nooptimizeradmission')
(R/'candidate-pass-allocation.json').write_text(json.dumps(allocation,indent=2));(R/'candidate-prompt.json').write_text(json.dumps(dict(version=prep.PROMPT_VERSION,system=prep.SYSTEM,request_budget=12,max_output_tokens=1400,one_pass_per_source=True),indent=2));start=time.monotonic()
for e in remaining:
 sid=e['source_id'];d=R/sid;segs=[];provider=''
 if sid=='NGttLyYktTw':raw=json.loads((d/'english-language-hypothesis-asr.json').read_text())['raw_asr'];provider='localEnglishASRlanguagehypothesis;platformHindi-captionmismatchquarantined'
 elif (d/'captions.en-orig.json3').exists():
  raw=None;provider='platformEnglishoriginalautomaticcaptions'
  for a in json.loads((d/'captions.en-orig.json3').read_text()).get('events',[]):
   text=''.join(s.get('utf8','') for s in a.get('segs',[])).strip()
   if text:segs.append(dict(start=a['tStartMs']/1000,end=(a['tStartMs']+a.get('dDurationMs',1000))/1000,text=text))
 elif (d/'raw-local-asr.json').exists():raw=json.loads((d/'raw-local-asr.json').read_text())['raw_asr'];provider='localEnglishonlyASRnotheard'
 else:raw=None
 if raw is not None:
  segs=[dict(start=a['start'],end=a['end'],text=a['text'].strip(),avg_logprob=a.get('avg_logprob'),no_speech_prob=a.get('no_speech_prob')) for a in raw.get('segments',[]) if a['text'].strip()]
 for i,s in enumerate(segs):s['id']=sid+'-s'+str(i)
 (d/'transcript-normalized.json').write_text(json.dumps(dict(source_id=sid,method=provider,segments=segs,uncertainty='machineASR/captionsnotindependentlyheard;sourceassertionsnotbiomechanicaltruth'),indent=2))
 cleaned=' '.join(s['text'] for s in segs).strip().lower()
 if cleaned in {'music','you','you you you','thanks for watching!',''}:
  reports.append(dict(source_id=sid,status='no_reliable_spoken_instruction;no_request',text=cleaned));continue
 # Lightweight anchors,notoptimalranking:shortmergedsourcepassages,sparsecoverage,onepass.
 chunks=[]
 for i,s in enumerate(segs):
  end=i
  while end+1<len(segs) and segs[end]['end']-s['start']<9:end+=1
  ss=segs[i:end+1];text=' '.join(x['text'] for x in ss);score=len(re.findall(r'\b(hip|hips|knee|knees|feet|stance|lower|bend|sit|pause|hold|comfortable|back|down)\b',text,re.I))
  if score:chunks.append((score,dict(id=sid+f'-p{i}-{end}',start=s['start'],end=ss[-1]['end'],text=text,asr_uncertainty=provider+';machineunverified'),set(x['id'] for x in ss)))
 selected=[];occupied=set()
 for score,c,ids in sorted(chunks,key=lambda x:(-x[0],x[1]['start'])):
  if not ids&occupied and len(c['text'])<1600:selected.append(c);occupied|=ids
  if len(selected)==3:break
 selected.sort(key=lambda c:c['start'])
 if not selected:reports.append(dict(source_id=sid,status='no_instruction_anchor;no_request'));continue
 packet=dict(source_id=sid,source_family=e['source_family'],split='development',rights_status=e['rights_status'],declared_context=e.get('title','')+';source assertions conditional;visualstateunknown;privatepreparationnotmodeladmission',segments=selected)
 (d/'candidate-packet.json').write_text(json.dumps(packet,indent=2));packets.append((e,packet))
# Credential stays only inprocessmemory;no retailappchanges.
env={}
for line in pathlib.Path('/Users/josemosciaro/Downloads/elec5620-ai-retail-main/elec5620-ai-retail/.env').read_text().splitlines():
 s=line.strip()
 if s and not s.startswith('#') and '=' in s:k,v=s.removeprefix('export ').split('=',1);env[k.strip()]=v.strip().strip('\"\'')
for group_start in range(0,len(packets),10):
 q=prep.PreparationQueue(R/'qwen-candidate-cache',base_url=env.get('ELEC5620_BASE_URL','http://10.167.60.148:8000/v1'),model='campus-qwen',max_requests=min(10,len(packets)-group_start),max_output_tokens=1400,timeout=35)
 for e,packet in packets[group_start:group_start+10]:
  try:
   result=q.run(packet,api_key=env['ELEC5620_API_KEY']);(R/e['source_id']/'candidate-response.json').write_text(json.dumps(result,indent=2));row=dict(source_id=e['source_id'],status='source_span_validated_proposals_notvisualacceptance',records=len(result['output']['records']),abstentions=len(result['output']['abstentions']),latency_seconds=result['latency_seconds'],cache_hit=result['cache_hit'],model=result['response_model'],usage=result.get('usage'))
  except Exception as ex:
   row=dict(source_id=e['source_id'],status='rejected_or_failed_no_reprompt',error_type=type(ex).__name__,reason=str(ex) if isinstance(ex,(ValueError,RuntimeError)) else 'connectionfailure;sensitivedetailsnotlogged')
  reports.append(row);(R/'candidate-pass-report.json').write_text(json.dumps(dict(reports=reports,wall_seconds=time.monotonic()-start,prepared_sources=len(remaining),requests_planned=len(packets),prompt_version=prep.PROMPT_VERSION),indent=2));print(json.dumps(row),flush=True)
  if row['status'].startswith('rejected') and row.get('error_type') not in ['ValueError']:raise SystemExit('Providerblocker;queuepreserved;nostepbypass')
print('candidatepasscomplete')
