"""Reencode a public ranged MP4 excerpt with a strict upstream payload budget."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.request import Request,urlopen


class Budget:
    def __init__(self,maximum):
        if maximum<=0:raise ValueError('Positive transfer budget required')
        self.maximum=maximum;self.used=0;self.lock=threading.Lock()

    def read(self,response):
        with self.lock:
            remaining=self.maximum-self.used
            if remaining<=0:raise ValueError('Upstream payload budget exhausted')
            chunk=response.read(min(65536,remaining));self.used+=len(chunk)
            return chunk


def byte_range(header,size):
    if header is None:return 0,size-1
    match=re.fullmatch(r'bytes=(\d+)-(\d*)',header)
    if not match:raise ValueError('Single explicit-start byte range required')
    start=int(match[1]);end=min(size-1,int(match[2])) if match[2] else size-1
    if start>end or start>=size:raise ValueError('Invalid byte range')
    return start,end


def handler_for(source_url,size,budget):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_HEAD(self):
            self.send_response(200);self.send_header('Content-Length',str(size))
            self.send_header('Accept-Ranges','bytes');self.send_header('Content-Type','video/mp4');self.end_headers()
        def do_GET(self):
            try:start,end=byte_range(self.headers.get('Range'),size)
            except ValueError:self.send_error(416);return
            try:
                request=Request(source_url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
                with urlopen(request,timeout=20) as upstream:
                    expected=f'bytes {start}-{end}/{size}'
                    if upstream.status!=206 or upstream.headers.get('Content-Range')!=expected:
                        raise ValueError('Source did not honor exact bounded range')
                    self.send_response(206);self.send_header('Content-Length',str(end-start+1))
                    self.send_header('Content-Range',expected);self.send_header('Accept-Ranges','bytes')
                    self.send_header('Content-Type','video/mp4');self.end_headers();self.connection.settimeout(3)
                    while True:
                        chunk=budget.read(upstream)
                        if not chunk:break
                        self.wfile.write(chunk)
            except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
            except Exception as exc:
                self.server.proxy_errors.append(type(exc).__name__+': '+str(exc))
                self.close_connection=True
    return Handler


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-url',required=True);parser.add_argument('--source-size',type=int,required=True)
    parser.add_argument('--start',type=float,required=True);parser.add_argument('--duration',type=float,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--max-bytes',type=int,default=30_000_000)
    args=parser.parse_args()
    if args.source_size<=0 or args.start<0 or not 0<args.duration<=60:raise ValueError('Invalid source/window bounds')
    budget=Budget(args.max_bytes);server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(args.source_url,args.source_size,budget))
    server.daemon_threads=True;server.proxy_errors=[]
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    args.output.parent.mkdir(parents=True,exist_ok=True);began=time.perf_counter()
    command=['/opt/homebrew/bin/ffmpeg','-hide_banner','-loglevel','error','-y','-rw_timeout','20000000',
             '-ss',str(args.start),'-i',f'http://127.0.0.1:{server.server_port}/video.mp4',
             '-t',str(args.duration),'-vf','fps=16,scale=min(960\\,iw):-2','-an','-c:v','libx264','-crf','20','-movflags','+faststart',str(args.output)]
    try:
        result=subprocess.run(command,capture_output=True,text=True,timeout=120)
        if result.returncode:raise RuntimeError(result.stderr[-2000:])
    except Exception as exc:
        args.output.with_suffix('.failure.json').write_text(json.dumps({
            'source_url':args.source_url,'source_bytes':args.source_size,
            'requested_start_seconds':args.start,'requested_duration_seconds':args.duration,
            'upstream_payload_bytes':budget.used,'max_upstream_payload_bytes':budget.maximum,
            'proxy_errors':server.proxy_errors,'error':str(exc)[-2000:],
            'status':'failed_excerpt_not_admitted_to_inference'},indent=2)+'\n')
        raise
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
    probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration:stream=width,height,avg_frame_rate,nb_frames','-of','json',str(args.output)]))
    if abs(float(probe['format']['duration'])-args.duration)>.15:raise ValueError('Truncated excerpt duration')
    subprocess.run(['/opt/homebrew/bin/ffmpeg','-v','error','-i',str(args.output),'-f','null','-'],check=True,capture_output=True)
    report={'source_url':args.source_url,'source_bytes':args.source_size,'requested_start_seconds':args.start,
            'requested_duration_seconds':args.duration,'upstream_payload_bytes':budget.used,'max_upstream_payload_bytes':budget.maximum,
            'output_bytes':args.output.stat().st_size,'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
            'probe':probe,'wall_seconds':time.perf_counter()-began,'proxy_errors':server.proxy_errors,
            'transform':'Accurate-seek trim, CFR16fps, max width960 preserving aspect, H264 CRF20, audio removed; no speed change',
            'limits':'Upstream response payload budget, not TCP/TLS overhead. Source clock/frame-offset assumptions require visual verification.'}
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
