import pathlib,json,subprocess,collections
p=pathlib.Path(__file__).parent;sid='DlS-GAF8Edg';v=p/(sid+'-registered.mp4')
r=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(v)]));dur=float(r['format']['duration'])
subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-i',str(v),'-vf',f'fps=1/{dur/19},scale=240:-1,tile=5x4','-frames:v','1',str(p/(sid+'.saved-context.jpg'))],check=True)
raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(v),'-vf','fps=1,scale=9:8,format=gray','-f','rawvideo','-'])
frames=[raw[i:i+72] for i in range(0,len(raw),72) if len(raw[i:i+72])==72];hs=[]
for frame in frames:
 h=0
 for y in range(8):
  for x in range(8):h=(h<<1)|int(frame[y*9+x]>frame[y*9+x+1])
 hs.append(h)
old=json.load(open(p/'dense-window-fingerprints-v3.json'))['entries'];flags=[]
for e in old:
 bh=[int(x,16) for x in e['frame_hashes']];br=[bytes.fromhex(x) for x in e['gray9x8_hex']];offs=collections.defaultdict(list)
 for i,h in enumerate(hs):
  for j,k in enumerate(bh):
   if (h^k).bit_count()<=8:offs[j-i].append(i)
 for off,starts in offs.items():
  if len(starts)<6:continue
  for start in starts:
   span=[i for i in range(start,min(start+8,len(hs))) if 0<=i+off<len(bh)]
   if len(span)<6 or sum((hs[i]^bh[i+off]).bit_count()<=8 for i in span)<6:continue
   mae=sum(abs(x-y) for i in span for x,y in zip(frames[i],br[i+off]))/(72*len(span))
   if mae<=3:flags.append({'prior_source':e['source_id'],'new_start':start,'prior_start':start+off,'mae':mae});break
  if any(x['prior_source']==e['source_id'] for x in flags):break
out={'source_id':sid,'dense_frames':len(hs),'dense_prior_source_count':len(old),'flags':flags,'sparse_preview_comparison':'batch12-preview-content-comparison.json','limitations':'Dense comparison covers cached preparation/prior-batch sources, sparse preview index covers71prior recordings; full inventory not exhaustively compared at every time/crop/retiming. No universal semantic uniqueness claim.'}
(p/'batch12-saved-content-dedup.json').write_text(json.dumps(out,indent=2))
(p/'batch12-dense-fingerprint.json').write_text(json.dumps({'source_id':sid,'frame_hashes':[f'{h:016x}' for h in hs],'gray9x8_hex':[x.hex() for x in frames]}))
print(json.dumps(out,indent=2))
