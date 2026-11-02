"""Fetch bounded public VOD playlists for attributed instructional-language research."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import urllib.parse
import urllib.request


def local_playlist(text,url):
    lines=text.splitlines();resources=[];rewritten=[];duration=0.
    if not lines or lines[0].strip()!='#EXTM3U' or '#EXT-X-ENDLIST' not in text:
        raise ValueError('A finite VOD media playlist is required')
    for line in lines:
        line=line.strip()
        if line.startswith(('#EXT-X-STREAM-INF','#EXT-X-MAP','#EXT-X-BYTERANGE')):
            raise ValueError('Select a plain media rendition; no recursive or byte-range fetching')
        if line.startswith('#EXT-X-KEY') and 'METHOD=NONE' not in line:
            raise ValueError('Encrypted/restricted media is outside this downloader scope')
        if line.startswith('#EXTINF:'):
            value=float(line.split(':',1)[1].split(',')[0])
            if not math.isfinite(value) or value<=0:raise ValueError('Finite segment duration required')
            duration+=value
        if line and not line.startswith('#'):
            remote=urllib.parse.urljoin(url,line);parsed=urllib.parse.urlparse(remote)
            if parsed.scheme!='https' or parsed.netloc!=urllib.parse.urlparse(url).netloc:
                raise ValueError('Same-host public HTTPS media only')
            name=f'segment-{len(resources):04}.ts';resources.append((remote,name));rewritten.append(name)
        else:rewritten.append(line)
    if not resources or not 0<duration<=360:raise ValueError('A nonempty <=6minute source is required')
    return '\n'.join(rewritten)+'\n',resources,duration


def fetch(url,limit):
    with urllib.request.urlopen(url,timeout=30) as response:
        content=bytearray()
        while chunk:=response.read(min(65536,limit-len(content)+1)):
            content.extend(chunk)
            if len(content)>limit:raise ValueError('Upstream byte budget exceeded')
        return bytes(content)


def packet_span(packets):
    intervals=[]
    for packet in packets:
        try:start=float(packet['pts_time']);duration=float(packet.get('duration_time',0))
        except (ValueError,KeyError,TypeError):continue
        if math.isfinite(start) and math.isfinite(duration) and duration>=0:intervals.append((start,start+duration))
    if not intervals:raise ValueError('Finite source packet clocks required')
    return max(end for _,end in intervals)-min(start for start,_ in intervals)


def source_packet_span(path):
    probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-protocol_whitelist','file,crypto,data','-show_packets',
                                             '-show_entries','packet=pts_time,duration_time','-of','json',str(path)]))
    return packet_span(probe['packets'])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True,type=Path);p.add_argument('--output-dir',required=True,type=Path);p.add_argument('--max-bytes',type=int,default=75_000_000);a=p.parse_args()
    a.output_dir.mkdir(exist_ok=True,parents=True);transferred=0;records=[]
    for source in json.loads(a.manifest.read_text()):
        folder=a.output_dir/source['id'];folder.mkdir(exist_ok=True);work=folder/'temporary-segments'
        if (folder/'download.json').exists():raise ValueError('Existing download receipt found; reuse rather than redownload')
        work.mkdir(exist_ok=True);playlist=fetch(source['playlist_url'],min(512000,a.max_bytes-transferred));transferred+=len(playlist)
        local,resources,duration=local_playlist(playlist.decode(),source['playlist_url']);segments=[]
        for url,name in resources:
            data=fetch(url,min(8_000_000,a.max_bytes-transferred));transferred+=len(data);(work/name).write_bytes(data)
            segments.append({'file':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        (work/'source.m3u8').write_text(local);video=folder/'instruction.mp4'
        subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-y','-protocol_whitelist','file,crypto,data','-i',str(work/'source.m3u8'),
                        '-map','0:v:0','-map','0:a:0','-vf','scale=512:-2,fps=16','-c:v','libx264','-preset','fast','-crf','28','-maxrate','360k','-bufsize','720k',
                        '-c:a','aac','-ac','1','-ar','16000','-b:a','48k','-movflags','+faststart',str(video)],check=True,capture_output=True)
        probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','stream=codec_type,width,height:format=duration','-of','json',str(video)]))
        actual=float(probe['format']['duration'])
        source_span=source_packet_span(work/'source.m3u8')
        if abs(actual-source_span)>.25 or {s['codec_type'] for s in probe['streams']}!={'video','audio'}:
            raise ValueError('Incomplete video/audio decode or duration mismatch')
        subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(video),'-f','null','-'],check=True,capture_output=True)
        audio=folder/'speech.m4a';subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-y','-i',str(video),'-vn','-c:a','copy',str(audio)],check=True,capture_output=True)
        receipt={'source':source,'duration_seconds':actual,'playlist_duration_seconds':duration,'source_packet_span_seconds':source_span,'upstream_bytes_this_source':len(playlist)+sum(x['bytes'] for x in segments),'upstream_bytes_batch_so_far':transferred,
                 'segments':segments,'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'video_bytes':video.stat().st_size,
                 'audio_sha256':hashlib.sha256(audio.read_bytes()).hexdigest(),'audio_bytes':audio.stat().st_size,'probe':probe,
                 'transform':'Full source at original speed;512px wide,CFR16,H264 CRF28,mono16kHz AAC48k; no crop; temporary source segments deleted after decode verification'}
        (folder/'download.json').write_text(json.dumps(receipt,indent=2)+'\n');shutil.rmtree(work);records.append(receipt)
        print(json.dumps({'id':source['id'],'seconds':actual,'upstream_bytes':receipt['upstream_bytes_this_source'],'video_bytes':video.stat().st_size}),flush=True)
    (a.output_dir/'downloads.json').write_text(json.dumps(records,indent=2)+'\n')


if __name__=='__main__':main()
