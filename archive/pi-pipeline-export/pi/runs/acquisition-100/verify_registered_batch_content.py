import pathlib,json,subprocess,collections,sys
p=pathlib.Path(__file__).parent;batch=json.load(open(p/sys.argv[1]));label=pathlib.Path(sys.argv[1]).stem.removeprefix('registered-');old=json.load(open(p/'dense-window-fingerprints-v3.json'))['entries'];old.append(json.load(open(p/'batch12-dense-fingerprint.json')))
for f in sorted(p.glob('batch*-dense-fingerprints.json')):
 if f.name!=label+'-dense-fingerprints.json':old+=json.load(open(f))
old=list({x['source_id']:x for x in old}.values())
def fingerprint(sid,path):
 raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vf','fps=1,scale=9:8,format=gray','-f','rawvideo','-']);frames=[raw[i:i+72] for i in range(0,len(raw),72) if len(raw[i:i+72])==72];hs=[]
 for frame in frames:
  h=0
  for y in range(8):
   for x in range(8):h=(h<<1)|int(frame[y*9+x]>frame[y*9+x+1])
  hs.append(h)
 return {'source_id':sid,'frame_hashes':[f'{h:016x}' for h in hs],'gray9x8_hex':[f.hex() for f in frames]}
inventory=json.load(open(p/json.load(open(p/'LATEST.json'))['collection_manifest']))
for sid in ['ckvHymGK3s0','VsOpvBmVOv0']:
 e=next(x for x in inventory['entries'] if x['source_id']==sid);old.append(fingerprint(sid,e['video_path']))
reports=[];new=[]
for item in batch:
 sid=item['source_id'];v=p/item['target_name'];pending=p/(v.stem+'.pending-context-verification.json')
 if not pending.exists():reports.append({'source_id':sid,'state':'no_completed_verification_receipt_skip'});continue
 proof=json.load(open(pending));dur=proof['duration'];subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-i',str(v),'-vf',f'fps=1/{dur/24},scale=240:-1,tile=5x5','-frames:v','1',str(p/(sid+'.saved-context.jpg'))],check=True)
 fp=fingerprint(sid,v);hs=[int(x,16) for x in fp['frame_hashes']];frames=[bytes.fromhex(x) for x in fp['gray9x8_hex']];flags=[]
 for e in old+new:
  bh=[int(x,16) for x in e['frame_hashes']];br=[bytes.fromhex(x) for x in e['gray9x8_hex']];offs=collections.defaultdict(list)
  for i,h in enumerate(hs):
   for j,k in enumerate(bh):
    if (h^k).bit_count()<=8:offs[j-i].append(i)
  found=False
  for off,starts in offs.items():
   if len(starts)<6:continue
   for start in starts:
    span=[i for i in range(start,min(start+8,len(hs))) if 0<=i+off<len(bh)]
    if len(span)<6 or sum((hs[i]^bh[i+off]).bit_count()<=8 for i in span)<6:continue
    mae=sum(abs(x-y) for i in span for x,y in zip(frames[i],br[i+off]))/(72*len(span))
    if mae<=3:flags.append({'prior_source':e['source_id'],'new_start':start,'prior_start':start+off,'mae':mae});found=True;break
   if found:break
 reports.append({'source_id':sid,'dense_frames':len(hs),'dense_prior_source_count':len(old)+len(new),'flags':flags,'state':'content_check_complete_saved_context_view_pending'});new.append(fp);print(sid,'densecomparison',len(old)+len(new)-1,'flags',flags,flush=True)
out={'reports':reports,'limitations':'Dense coverage is cached22source index, ChrisFreytag, existingDrBaird, TUTO, completed priorbatch and thisbatch. Sparse preview comparison scope is recorded separately. Does not certify every crop/retiming/shortexcerpt.'}
(p/(label+'-saved-content-dedup.json')).write_text(json.dumps(out,indent=2));(p/(label+'-dense-fingerprints.json')).write_text(json.dumps(new));print(json.dumps(out,indent=2))
