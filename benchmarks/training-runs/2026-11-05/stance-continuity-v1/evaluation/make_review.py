"""Display existing source pixels only; no pose model or candidate policy."""
from pathlib import Path
import hashlib
import io
import json
import subprocess
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[5]
PACKET=ROOT/'benchmarks/private/four-component-measurement-v2/PACKET.json'
PRIVATE=ROOT/'benchmarks/private/stance-continuity-v1/evaluation'
TIMES=[49,50,50.2,50.4,51,51.2,51.4,51.6,51.8,52,53.4,53.6,53.8,54.4,55.2,58.4,58.6,58.8,59.2,62.4,62.6,62.8,63,63.2]
CROP=(220,220,380,325)

def main():
    packet=json.loads(PACKET.read_text())
    rows=sorted((r for r in packet['rows'] if r['view']=='front'),key=lambda r:r['packet_frame_index'])
    rgb=subprocess.run(['ffmpeg','-v','error','-i',str(PACKET.parent/'front-canonical-5hz.mkv'),'-f','rawvideo','-pix_fmt','rgb24','-'],check=True,capture_output=True).stdout
    frame_bytes=640*360*3
    assert len(rgb)==len(rows)*frame_bytes
    frames={}
    for index,row in enumerate(rows):
        assert row['packet_frame_index']==index
        raw=rgb[index*frame_bytes:(index+1)*frame_bytes]
        assert hashlib.sha256(raw).hexdigest()==row['rgb_sha256']
        frames[round(row['source_pts_seconds'],3)]=Image.frombytes('RGB',(640,360),raw)
    assert all(t in frames for t in TIMES)
    sheet=Image.new('RGB',(4*320,6*240),'white')
    draw=ImageDraw.Draw(sheet)
    for index,t in enumerate(TIMES):
        x=(index%4)*320;y=(index//4)*240
        crop=frames[t].crop(CROP).resize((320,210),Image.Resampling.NEAREST)
        sheet.paste(crop,(x,y))
        draw.text((x+4,y+216),f'Healthfx SOURCE {t:.1f}s',fill='black')
    PRIVATE.mkdir(parents=True,exist_ok=True)
    output=PRIVATE/'shoe-contact.png'
    sheet.save(output)
    check=Image.open(output)
    assert check.size==(1280,1440)
    result={'new_model_calls':0,'frames_verified':len(rows),'review_times':TIMES,'crop':list(CROP),'output':str(output),'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'packet_sha256':hashlib.sha256(PACKET.read_bytes()).hexdigest()}
    Path(__file__).with_name('REVIEW_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
