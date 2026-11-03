import json,pathlib
p=pathlib.Path(__file__).parent
for name in ['bodyweight-nonCC-discovery-05.json','bodyweight-nonCC-discovery-06.json']:
 for line in (p/name).read_text().splitlines():
  try:j=json.loads(line)
  except ValueError:continue
  ids={'RoyfbpR5nmA','vE6z5hARhKs','oas5rJiC61w','aUpuffoGm_A','LyidZ42Iy9Q','cB0cOX7gePg','otzWCWpuW-A','k3joOwL4cvg'}
  print(json.dumps({'file':name,'query':j.get('original_url'),'examples':[{'id':e.get('id'),'channel':e.get('channel'),'title':e.get('title')} for e in j.get('entries',[]) if e.get('id') in ids]},ensure_ascii=False))
for item in json.loads((p/'registered-batch17.json').read_text()):
 m=json.loads((p/item['metadata_file']).read_text());aa=[{k:f.get(k) for k in ['format_id','language','format_note','filesize','filesize_approx','abr']} for f in m['formats'] if (f.get('acodec') or '').startswith('mp4a') and f.get('vcodec')=='none' and f.get('protocol')=='https'];print(json.dumps({'source_id':item['source_id'],'audio_tracks':aa},ensure_ascii=False))
