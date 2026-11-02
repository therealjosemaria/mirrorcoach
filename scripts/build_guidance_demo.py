"""Build a private review page for narrated posture-feedback research replays."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path


def build(root,manifest):
    root=Path(root).resolve();cards=[]
    for clip in manifest['clips']:
        path=(root/clip['file']).resolve();name=path.relative_to(root).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest()!=clip['sha256']:raise ValueError('Demo media hash mismatch')
        if not clip['original_url'].startswith(('http://','https://')):raise ValueError('HTTP original link required')
        file=escape(name,quote=True);title=escape(clip['title'])
        cards.append(f'''<article><h2>{title}</h2><p>Original footage: {clip['source_seconds']}s.
Prototype: {clip['prototype_seconds']}s. {escape(clip['note'])}</p>
<video controls playsinline preload="metadata" src="{file}"></video>
<p><a href="{file}">Open narrated prototype: {title}</a> · <a href="{escape(clip['original_url'],quote=True)}">View unmodified review footage</a></p></article>''')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mirror PT — posture-feedback prototype</title><style>
body{font:17px/1.5 system-ui;max-width:960px;margin:auto;padding:20px;background:#101820;color:#edf4fa}
a{color:#a4d9ff}video{width:100%;max-height:600px;background:black}article{border-top:1px solid #667;margin-top:28px}h2{line-height:1.3}</style>
<h1>Mirror PT: posture feedback you can inspect</h1>
<p>This version generates specific knee-range reinforcement and reference-matching coaching drafts.
These videos contain local synthetic narration, not the performer's original audio. They are saved-video
replays with a supplied squat context. Automatic exercise recognition and glasses delivery are not tested here.</p>
<p>The spoken reinforcement covers overall knee-bend range only. Symmetry, knee tracking, foot loading
and spinal shape are unassessed. This is not a whole-form approval or independently validated corrective advice.</p>
<p>No response or timestamp marking is requested. The source approvals are retained separately.</p>
'''+'\n'.join(cards)+'''
<h2>What the corrective branches say</h2>
<p>Reduced knee-bend feature control: “To match this squat reference, try a little more knee bend.”</p>
<p>Increased hip-relative-bend feature control: “Keep your chest lifted as your hips and knees bend together.”</p>
<p>Those branches were checked with synthetic feature changes, not independently labelled bad-form video.
They are not narrated over the original good-form demonstrations.</p>
<p><a href="evaluation.json">Evaluation and limitations</a> · <a href="demo-manifest.json">Media provenance</a></p>
<p>Footage: David Strömbäck, Sangxia Huang, Valentin Radu, MM-Fit RGB v2,
<a href="https://zenodo.org/records/7672767">source</a>,
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
Derivatives trimmed/cropped, resampled to16fps, overlaid and given synthetic narration.
No creator endorsement implied. A labelled frozen-frame tail lets speech finish when needed.</p></html>\n'''


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    (args.root/'index.html').write_text(build(args.root,json.loads((args.root/'demo-manifest.json').read_text())))
    print((args.root/'index.html').resolve())


if __name__=='__main__':main()
