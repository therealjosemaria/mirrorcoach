#!/usr/bin/env python3
"""User-invoked local desktop activation; no password/secret agent of its own."""
import json,os,pathlib,re,signal,subprocess,time
R=pathlib.Path('/run/user/1000/mirror-pt-nm-gui-trial')
assert os.getuid()==1000 and (R/'panel-paused.json').exists(),'No protected handoff is ready.'
sid=os.environ.get('XDG_SESSION_ID','self')
def call(a):return subprocess.run(a,capture_output=True,text=True,check=True).stdout.strip()
assert call(['loginctl','show-session',sid,'-p','Active','--value'])=='yes'
assert call(['loginctl','show-session',sid,'-p','Remote','--value'])=='no'
assert call(['loginctl','show-session',sid,'-p','Type','--value']) in ['wayland','x11']
assert 'State:\tT' in pathlib.Path('/proc/1569/status').read_text()
old=json.loads((R/'desktop-agent.json').read_text())['pid']
assert pathlib.Path(os.readlink('/proc/'+str(old)+'/exe')).name=='nm-applet'
env_old={}
for v in pathlib.Path('/proc/'+str(old)+'/environ').read_bytes().split(bytes([0])):
 k,_,z=v.partition(b'=');env_old[k]=z
assert all(env_old.get(('XDG_'+n+'_HOME').encode(),b'').startswith(str(R).encode()+b'/') for n in ['DATA','CACHE','CONFIG'])
# Start the isolated applet AFTER the conflicting panel has gone, rather than
# relying on a registration attempt that already failed while it was present.
os.kill(old,signal.SIGTERM)
for _ in range(50):
 try:os.readlink('/proc/'+str(old)+'/exe')
 except FileNotFoundError:break
 time.sleep(.1)
else:raise RuntimeError('Previous isolated applet did not exit; no activation.')
env=dict(os.environ,GSETTINGS_BACKEND='memory',GDK_BACKEND='wayland',XDG_RUNTIME_DIR='/run/user/1000',WAYLAND_DISPLAY='wayland-0',DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1000/bus')
for n in ['DATA','CACHE','CONFIG']:env['XDG_'+n+'_HOME']=str(R/n.lower())
p=subprocess.Popen(['/usr/bin/nm-applet','--indicator'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
t=R/'desktop-agent.tmp';t.write_text(json.dumps({'pid':p.pid,'local_session':sid,'active':True,'remote':False}));t.replace(R/'desktop-agent.json')
time.sleep(2);assert p.poll() is None,'Isolated applet exited; no activation.'
rows=call(['nmcli','-t','-f','NAME,DBUS-PATH','connection','show']).splitlines()
path=next(x.split(':',1)[1] for x in rows if x.startswith('MirrorPT-UniQwen-GUI-Trial:'))
assert path.startswith('/org/freedesktop/NetworkManager/Settings/')
# Unlike nmcli connection up, this caller does not register a CLI secret agent.
activation_started=time.monotonic()
out=call(['busctl','--system','call','org.freedesktop.NetworkManager','/org/freedesktop/NetworkManager','org.freedesktop.NetworkManager','ActivateConnection','ooo',path,'/','/'])
# Pin the public ActiveConnection return, not the reusable profile name.
match=re.fullmatch(r'o "(/org/freedesktop/NetworkManager/ActiveConnection/[0-9]+)"',out)
if not match:raise RuntimeError('Unexpected public activation reply; no readiness.')
tmp=R/'activation-receipt.tmp'
tmp.write_text(json.dumps({'active_path':match.group(1),'activation_monotonic':activation_started,'ready':False}))
tmp.replace(R/'activation-receipt.json')
print('Activation requested. Readiness has NOT been established. Keep credentials blank.',flush=True)
