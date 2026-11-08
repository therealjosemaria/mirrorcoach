import subprocess,os,json,uuid,urllib.request,urllib.error
from pathlib import Path
root=Path('/Users/josemosciaro/meta_pt')
key=os.environ['GROQ_API_KEY']
audio=subprocess.check_output(['ffmpeg','-v','error','-i','/private/tmp/mirrorpt-technique-response-speech/voice-check.wav','-vn','-ar','16000','-ac','1','-f','mp3','pipe:1'])
boundary='mirrorpt-'+uuid.uuid4().hex
parts=[]
for name,value in [('model','whisper-large-v3-turbo'),('response_format','verbose_json'),('language','en'),('timestamp_granularities[]','segment')]:
 parts.append(('--'+boundary+'\r\nContent-Disposition: form-data; name="'+name+'"\r\n\r\n'+value+'\r\n').encode())
parts.append(('--'+boundary+'\r\nContent-Disposition: form-data; name="file"; filename="review.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode()+audio+b'\r\n')
parts.append(('--'+boundary+'--\r\n').encode())
req=urllib.request.Request('https://api.groq.com/openai/v1/audio/transcriptions',data=b''.join(parts),headers={'Authorization':'Bearer '+key,'Content-Type':'multipart/form-data; boundary='+boundary,'User-Agent':'MirrorPT/0.1 (media-review)'})
with urllib.request.urlopen(req,timeout=40) as r:d=json.load(r)
assert d.get('text') and d.get('segments'),'Missing transcript or timestamps'
folder=root/'benchmarks/training-runs/2026-11-09/technique-response-v1/speech';folder.mkdir(parents=True,exist_ok=True)
(folder/'TRANSCRIPT.json').write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({'text':d['text'],'segments':[{k:s[k] for k in ('start','end','text')} for s in d['segments']]},indent=2))
