"""Build a local video/phase review page; all labels start as unreviewed drafts."""
import argparse
import json
from pathlib import Path


def build(root):
    root = Path(root)
    sources = {r['id']: r for r in json.loads((root / 'download-manifest.json').read_text())['clips']}
    clips = json.loads((root / 'review/clips.json').read_text())
    config = []
    for clip in clips:
        path = Path(clip['path']).resolve()
        # Keep the page's media references inside its own directory.
        filename = str(path.relative_to((root / 'review').resolve()))
        source = sources[clip['source_id']]
        config.append({'id': clip['id'], 'display_name': clip.get('display_name', clip['id']),
                       'file': filename, 'sha256': clip['sha256'],
                       'source_url': source['source_url'], 'license': source['license'],
                       'artist': source['artist_html'], 'source_start': clip['source_start_seconds'],
                       'source_end': clip['source_end_seconds'],
                       'notice': source.get('notice', ''),
                       'review_context': clip.get('review_context', '')})
    data = json.dumps(config).replace('<', '\\u003c')
    return TEMPLATE.replace('__CONFIG__', data)


TEMPLATE = r'''<!doctype html><meta charset="utf-8">
<title>Mirror PT — squat review</title>
<style>body{font:17px system-ui;max-width:960px;margin:24px auto;padding:0 16px;background:#10151b;color:#eef3f7}video{width:100%;max-height:480px;background:black}button,select,input,textarea{font:inherit;padding:8px;margin:4px}textarea{width:94%;min-height:80px}a{color:#9ad9ff}table{border-collapse:collapse;width:100%}td,th{padding:8px;border:1px solid #667}#status{color:#ffd58e}</style>
<h1>Mirror PT: squat review</h1>
<p>Draft material for Jose. Review each variation separately. No form label is assumed from the title or narration.</p>
<select id="clip"></select><p id="provenance"></p><p id="notice"></p><p id="context"></p><a id="source" target="_blank" rel="noreferrer">Original source / licence context</a> · <a href="source-attribution.json">Source attribution manifest</a>
<video id="video" controls preload="metadata"></video>
<p id="clock">Load video to inspect timing.</p>
<button id="back">−1 frame</button><button id="forward">+1 frame</button>
<button id="start">Mark descent start</button><button id="bottom">Mark bottom reached</button><button id="up">Mark ascent start</button><button id="end">Mark return to standing</button>
<p id="status">Marks are proposals until you approve the export.</p>
<table><thead><tr><th>Rep</th><th>Start / bottom / ascent / end (s)</th><th>Descent / bottom hold / ascent (s)</th></tr></thead><tbody id="rows"></tbody></table>
<button id="undo">Remove last repetition</button>
<p>Mark complete observed cycles only. Note partials, occlusion, cuts, supported/weighted variations and uncertain boundaries below. Judge each clip independently; no expected count is supplied.</p>
<label>Form observations and intended depth/tempo target (unknown is valid):<textarea id="notes" placeholder="Describe what is observable, which fault definitions apply, and any exceptions. A half-squat demonstration is not automatically a depth fault."></textarea></label>
<p><label>Reviewer <input id="reviewer" value="Jose"></label><label><input id="approved" type="checkbox">I reviewed the marks and notes for this clip</label></p>
<button id="save">Download review JSON for this clip</button>
<p>Nothing is uploaded. Download the JSON before switching clips or closing this page. Exports preserve source mapping and media hash. Blank notes mean form judgement is unresolved, even if timing marks are reviewed.</p>
<script>
const clips=__CONFIG__;
const el=id=>document.getElementById(id), video=el('video');
let repetitions=[],marks={},current;
function round(x){return Math.round(x*1000)/1000;}
function render(){el('rows').replaceChildren();repetitions.forEach((r,i)=>{const tr=document.createElement('tr');[i+1,[r.start,r.bottom,r.ascent,r.end].join(' / '),[r.bottom-r.start,r.ascent-r.bottom,r.end-r.ascent].map(round).join(' / ')].forEach(value=>{const td=document.createElement('td');td.textContent=value;tr.append(td);});el('rows').append(tr);});}
function load(){current=clips[Number(el('clip').value)];repetitions=[];marks={};el('notes').value='';el('approved').checked=false;video.src=current.file;el('provenance').textContent=current.display_name+' — '+current.license+'; source '+current.source_start+'–'+current.source_end+'s. Attribution is retained in the download manifest.';el('notice').textContent=current.notice;el('context').textContent=current.review_context;el('source').href=current.source_url;el('status').textContent='New clip: unreviewed; pending marks cleared.';render();}
clips.forEach((c,i)=>{const option=document.createElement('option');option.value=i;option.textContent=c.display_name;el('clip').append(option);});el('clip').onchange=load;
function step(delta){video.pause();if(Number.isFinite(video.duration))video.currentTime=Math.max(0,Math.min(video.duration,video.currentTime+delta/16));}
el('back').onclick=()=>step(-1);el('forward').onclick=()=>step(1);
function mark(key){video.pause();marks[key]=round(video.currentTime);el('approved').checked=false;el('status').textContent=key+' marked at '+marks[key]+'s';if(key==='end'){
 const r=marks,last=repetitions.at(-1);
 if(!['start','bottom','ascent','end'].every(k=>Number.isFinite(r[k]))||!(r.start<r.bottom&&r.bottom<=r.ascent&&r.ascent<r.end)||last&&r.start<last.end){el('status').textContent='Invalid or overlapping marks: start < bottom ≤ ascent < end required.';return;}
 repetitions.push({...r});marks={};render();}}
el('start').onclick=()=>mark('start');el('bottom').onclick=()=>mark('bottom');el('up').onclick=()=>mark('ascent');el('end').onclick=()=>mark('end');
el('undo').onclick=()=>{repetitions.pop();marks={};el('approved').checked=false;render();};el('notes').oninput=()=>el('approved').checked=false;
video.ontimeupdate=()=>{el('clock').textContent='Clip '+video.currentTime.toFixed(3)+'s | Source '+(current.source_start+video.currentTime).toFixed(3)+'s';};
function exportReview(){return {schema_version:1,clip_id:current.id,sha256:current.sha256,source_url:current.source_url,license:current.license,source_start_seconds:current.source_start,reviewer:el('reviewer').value.trim(),timing_status:el('approved').checked?'reviewed':'draft',form_status:el('approved').checked&&el('notes').value.trim()?'reviewed_notes_only':'unresolved',repetitions:repetitions.map(r=>({...r,descent_seconds:round(r.bottom-r.start),bottom_hold_seconds:round(r.ascent-r.bottom),ascent_seconds:round(r.end-r.ascent),duration_seconds:round(r.end-r.start)})),form_notes:el('notes').value,exported_at:new Date().toISOString(),limits:'Reviewer notes require structured fault labels before training. Source playback speed not independently verified.'};}
el('save').onclick=()=>{if(!el('reviewer').value.trim()){el('status').textContent='Reviewer name required.';return;}const blob=new Blob([JSON.stringify(exportReview(),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=current.id+'-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
load();
</script>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    dest = args.root / 'review/index.html'
    dest.write_text(build(args.root))
    print(dest.resolve())


if __name__ == '__main__':
    main()
