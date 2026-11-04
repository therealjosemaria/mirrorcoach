"""Render frozen stance-coaching evidence; no detection or learned generation."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    root = parser.parse_args().root
    contract = json.loads((root/'CONTRACT.json').read_text())
    cached = json.loads((root/'CACHED_RESULTS.json').read_text())
    transfer = json.loads((root/'TRANSFER_RESULTS.json').read_text())
    if not cached['passed'] or not transfer['passed']:
        raise ValueError('Render only the completed frozen pass')
    from PIL import Image, ImageDraw, ImageOps
    private = Path(contract['transfer']['images']['matched']['path']).parent
    def canvas(current_path, reference_path, title, time, ratio, message, hold=False):
        current = Image.open(current_path).convert('RGB')
        reference = Image.open(reference_path).convert('RGB')
        im = Image.new('RGB', (960,430), '#111827'); draw = ImageDraw.Draw(im)
        draw.text((15,12), title, fill='white')
        draw.text((15,33), f'Source {time:.4f}s | relative width {ratio:.3f} | target band 0.900-1.100',fill='white')
        draw.text((15,55), 'CURRENT' + (' | REVIEW HOLD - no new observations' if hold else ''),fill='#fbbf24')
        draw.text((490,55), 'SELECTED TARGET - same demonstrator',fill='#93c5fd')
        for x, image in [(0,current),(480,reference)]:
            image = ImageOps.contain(image, (480,285))
            im.paste(image,(x+(480-image.width)//2,80+(285-image.height)//2))
        if message: draw.text((15,385), message,fill='#86efac')
        draw.text((15,410),'Stance width only; no whole-squat judgement. Target-based setup practice.',fill='#cbd5e1')
        return im
    frames = []; snapshots = []; labels = []
    for window, result in zip(contract['windows'],cached['windows']):
        active = None
        for info,row in zip(window['frames'],result['rows']):
            if row['feedback']: active = row['feedback']['message']
            frame = canvas(info['path'],contract['ucla_reference']['path'],
                f"UCLA - BHIP How to: Air Squat | {window['id']} | {row['prediction']['relationship']}",
                row['source_pts_seconds'],row['prediction']['relative_ratio'],active)
            frames.append(frame)
        snapshots.append(frames[-1]); labels.append(result['events'][0]['message'])
        last = result['rows'][-1]
        held = canvas(window['frames'][-1]['path'],contract['ucla_reference']['path'],
            f"UCLA - BHIP How to: Air Squat | {window['id']} | {last['prediction']['relationship']}",
            last['source_pts_seconds'],last['prediction']['relative_ratio'],active,hold=True)
        frames.extend([held]*14)
    for case,key in zip(transfer['cases'],['narrower','matched']):
        snapshots.append(canvas(contract['transfer']['images'][key]['path'],contract['transfer']['images']['reference']['path'],
            f"Royal Navy - 2. Air Squat | {case['id']} | {case['prediction']['relationship']}",
            case['source_pts_seconds'],case['prediction']['relative_ratio'],case['feedback']['message']))
        labels.append(case['feedback']['message'])
    output = private/'ucla-stance-two-outcomes-review.mp4'
    command = ['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','rgb24','-video_size','960x430',
        '-framerate','10','-i','pipe:0','-an','-c:v','libx264','-crf','28','-pix_fmt','yuv420p',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for frame in frames: proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Review encoding failed')
    probes = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)],text=True))
    streams = probes['streams']
    assert len(streams)==1 and streams[0]['codec_type']=='video'
    assert int(streams[0]['nb_frames'])==80 and abs(float(probes['format']['duration'])-8)<.01
    contact = Image.new('RGB',(960,430*6),'white')
    for i,im in enumerate(snapshots): contact.paste(im,(0,i*430)); im.save(private/f'case-{i+1}.png')
    contact.save(private/'all-six-cases.png')
    page = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Stance-width coaching review</title><style>body{font:18px system-ui;background:#111827;color:white;max-width:1000px;margin:30px auto}img,video{width:100%}section{margin:32px 0}</style><h1>Stance-width coaching: six cases</h1><p>UCLA - BHIP How to: Air Squat: four selected 0.6-second windows. Each is followed by a labeled 1.4-second reading hold. Source times remain shown. Text coaching only; no audio or live test.</p><video controls src="'+output.name+'"></video>'
    for i,message in enumerate(labels):
        page += f'<section><h2>Case {i+1}</h2><p>{html.escape(message)}</p><img src="case-{i+1}.png" alt="Current stance, selected target and measured evidence"></section>'
    (private/'review.html').write_text(page+'</html>')
    files = [output,private/'all-six-cases.png',private/'review.html']+[private/f'case-{i+1}.png' for i in range(6)]
    receipt = dict(video_frames=80,duration_seconds=8,observed_frames=24,review_hold_frames=56,new_pose_calls=0,
        audio_streams=0,files={str(p):dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for p in files})
    with (root/'REVIEW_ARTIFACTS.json').open('x') as stream: json.dump(receipt,stream,indent=2)
    print(json.dumps(dict(rendered=True,review_page=str(private/'review.html'),video=str(output),cases=6)))


if __name__ == '__main__':
    main()
