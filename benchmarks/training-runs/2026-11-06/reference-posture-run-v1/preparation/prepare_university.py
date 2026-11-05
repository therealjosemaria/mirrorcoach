"""Prepare source-only timestamped contacts; no inference or model outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def times(duration):
    if not duration > 0:
        raise ValueError('Positive source duration required')
    return [round(duration*f,3) for f in (.08,.20,.32,.44,.56,.68,.80,.92)]


def main():
    from PIL import Image,ImageDraw
    parser=argparse.ArgumentParser()
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args();data=json.loads(a.manifest.read_text());sources=data['sources']
    if len(sources)!=1 or len({s['source_id'] for s in sources})!=1:
        raise ValueError('Exactly one already-screened unloaded source candidate required')
    a.out.mkdir(parents=True,exist_ok=True);records=[]
    for source in sources:
        path=Path(source['video_path'])
        if source['assigned_role']!='training_pool':raise ValueError('Training pool only')
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=source['sha256']:raise ValueError('Source hash mismatch')
        sid=source['source_id'];folder=a.out/sid;folder.mkdir(exist_ok=False)
        sheet=Image.new('RGB',(1280,4*390),'white');draw=ImageDraw.Draw(sheet);frames=[]
        duration = source.get('source_duration')
        if duration is None:
            duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(path)],text=True).strip())
        for i,t in enumerate(source['selected_times']):
            frame=folder/f'{i:02}.png'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-ss',str(t),'-i',str(path),'-frames:v','1',str(frame)],check=True)
            im=Image.open(frame).convert('RGB');size=list(im.size);im.thumbnail((640,360));x=(i%2)*640;y=(i//2)*390
            sheet.paste(im,(x,y));draw.text((x+5,y+362),sid+' / '+str(t)+'s',fill='black')
            frames.append(dict(requested_source_seconds=t,path=str(frame),sha256=hashlib.sha256(frame.read_bytes()).hexdigest(),size=size))
        contact=a.out/(sid+'-contact.jpg');sheet.save(contact,quality=85)
        records.append(dict(source_id=sid,source_sha256=digest,frames=frames,contact_path=str(contact),contact_sha256=hashlib.sha256(contact.read_bytes()).hexdigest()))
    (a.out/'CONTACTS.json').write_text(json.dumps(dict(records=records,new_pose_calls=0,new_sources=0),indent=2)+'\n')


if __name__=='__main__':main()
