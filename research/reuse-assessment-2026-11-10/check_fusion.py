"""Verify the publisher's public fusion archive without unpickling/executing it."""
import hashlib,json,time,urllib.parse,urllib.request,zipfile
from html.parser import HTMLParser
from pathlib import Path

LIMIT=64*1024**2
FILE_ID='1VdjGkkohQUBxxLoOtB_QX3H_06DJQ42C'

class DownloadForm(HTMLParser):
    def __init__(self):super().__init__();self.action=None;self.fields={};self.active=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='form' and a.get('id')=='download-form':
            action=a.get('action','')
            u=urllib.parse.urlparse(action)
            if u.scheme!='https' or u.hostname!='drive.usercontent.google.com' or u.path!='/download':
                raise ValueError('Unexpected download destination')
            self.action=action;self.active=True
        if self.active and tag=='input' and a.get('type')=='hidden' and a.get('name'):
            self.fields[a['name']]=a.get('value','')
    def handle_endtag(self,tag):
        if tag=='form':self.active=False


def main():
    out=Path('/private/tmp/mirrorpt-reuse-evidence-20261110');out.mkdir(exist_ok=True)
    url='https://drive.usercontent.google.com/download?'+urllib.parse.urlencode({'id':FILE_ID,'export':'download'})
    with urllib.request.urlopen(url,timeout=30) as r:
        first=r.read(20000)
    form=DownloadForm();form.feed(first.decode())
    assert form.action and form.fields.get('id')==FILE_ID
    url=form.action+'?'+urllib.parse.urlencode(form.fields)
    path=out/'biocoach-fusion.pth';size=0;digest=hashlib.sha256();start=time.monotonic()
    with urllib.request.urlopen(url,timeout=60) as r,path.open('wb') as f:
        assert 'text/html' not in r.headers.get('Content-Type','')
        if r.headers.get('Content-Length'):assert int(r.headers['Content-Length'])<=LIMIT
        while block:=r.read(1024**2):
            size+=len(block)
            assert size<=LIMIT and time.monotonic()-start<180
            digest.update(block);f.write(block)
    with zipfile.ZipFile(path) as z:
        entries=[dict(name=i.filename,bytes=i.file_size) for i in z.infolist()]
    assert any(r['name'].endswith('data.pkl') for r in entries)
    result=dict(full_checkpoint_retrieved=True,source='BioCoach official README original-QEVD cross-attention link',
                google_large_file_confirmation=True,bytes=size,sha256=digest.hexdigest(),
                torch_zip_container=True,archive_entry_count=len(entries),tensor_storage_entries=sum('/data/' in r['name'] for r in entries),
                unpickled=False,executed=False,publisher_checksum_available=False,
                meaning='Archive retrieval and container verified, not quality, trained provenance or runtime compatibility')
    Path(__file__).with_name('FUSION_LINK_CHECK.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
