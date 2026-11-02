"""Build a small static review page without timestamp or upload requirements."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path


def build(root, manifest):
    root = Path(root).resolve()
    cards = []
    figure_html=''
    if manifest.get('statistics_figure'):
        item=manifest['statistics_figure'];path=(root/item['file']).resolve()
        name=path.relative_to(root).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Figure hash mismatch')
        figure_html=f'<h2>Observed tempo spread</h2><p>Source-balanced descriptive statistics, not a correctness interval or assumed bell curve.</p><a href="{escape(name,quote=True)}"><img style="width:100%" src="{escape(name,quote=True)}" alt="Accepted squat tempo samples by named source"></a>'
    for clip in manifest['clips']:
        links = {}
        for kind in ('original', 'diagnostic'):
            item = clip[kind]
            path = (root / item['file']).resolve()
            name = path.relative_to(root).as_posix()
            if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
                raise ValueError('Review media hash mismatch')
            links[kind] = escape(name, quote=True)
        title = escape(clip['display_name'])
        if clip['review_role'] == 'already_reviewed_anchor':
            prompt = 'Already accepted by Jose. Reference anchor only; no repeated review requested.'
        elif clip['review_role'] == 'accepted_training_reference':
            prompt = 'Posture, tempo and view accepted by Jose. Used as an additional training reference; no repeated review requested.'
        elif clip['review_role'] == 'accepted_evaluation_example':
            prompt = 'Posture, tempo and view accepted by Jose. Kept for evaluation, excluded from fitting; no repeated review requested.'
        elif clip['review_role'] == 'unreviewed_evidence_only':
            prompt = 'New evaluation footage; technique has not been approved. Evidence only, no review or timestamp marking requested for this pack.'
        elif clip['review_role'] == 'pending_high_level_review':
            prompt = ('When available, reply using this clip name: Is the visible squat posture a suitable '
                      'reference, a different valid variation, or insufficient to judge? Is its tempo suitable '
                      'for this example? Is the view adequate? Optional brief notes; no timestamps needed.')
        else:
            raise ValueError('Unknown review role')
        source = clip['source_url']
        if not source.startswith(('https://', 'http://')):
            raise ValueError('HTTP source attribution required')
        cards.append(f'''<article><h2>{title}</h2><p>{escape(clip['description'])}</p>
<p>{escape(prompt)}</p><h3>ORIGINAL — review this first</h3>
<video controls playsinline preload="metadata" src="{links['original']}"></video>
<p><a href="{links['original']}">Open ORIGINAL: {title}</a></p>
<details><summary>Optional estimator diagnostics — estimates, not technique verdicts</summary>
<video controls playsinline preload="none" src="{links['diagnostic']}"></video>
<p><a href="{links['diagnostic']}">Open DIAGNOSTICS: {title}</a></p></details>
<p class="source">{escape(clip['attribution'])} <a href="{escape(source, quote=True)}">Source</a>.
{escape(clip['transforms'])}</p></article>''')
    pending=any(c['review_role']=='pending_high_level_review' for c in manifest['clips'])
    unreviewed=any(c['review_role']=='unreviewed_evidence_only' for c in manifest['clips'])
    status=('This batch includes unreviewed examples. Reply only for pending clips when available.' if pending else
            'New evidence is unreviewed; no acceptance or useful-coaching accuracy is assumed. No response is requested.' if unreviewed else
            'All clips in this batch have been accepted by Jose. No further review is requested.')
    reply=('Reply in the chat when available, identifying each pending clip by its full name.' if pending else 'No response is needed for this evidence pack.')
    return '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mirror PT — named posture and tempo review</title>
<style>body{font:17px/1.5 system-ui;margin:auto;max-width:950px;padding:20px;background:#101820;color:#edf4fa}
a{color:#a4d9ff}article{border-top:1px solid #708090;margin-top:30px;padding-top:12px}
video{display:block;width:100%;max-height:560px;background:#000}summary{cursor:pointer;padding:12px 0}
.source{font-size:.85em;color:#b9cbd8}h2{line-height:1.25}</style>
<h1>Mirror PT: posture and tempo</h1>
<p>__REVIEW_STATUS__</p>
<p>Watch ORIGINAL footage before optional diagnostics. Activity labels do not establish correct form.
Reference distance is not a correctness score, and matching a reference does not establish safety.</p>
<p>__REPLY__ No frame marking,
new account, phone/glasses trial or file export is needed. This static page saves and uploads no answers.</p>
'''.replace('__REVIEW_STATUS__',escape(status)).replace('__REPLY__',escape(reply)) + '<p>'+escape(manifest.get('audit_note',''))+'</p>' + figure_html + '\n'.join(cards) + '<p><a href="review-manifest.json">Provenance and media hashes</a></p></html>\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.root / 'review-manifest.json').read_text())
    (args.root / 'index.html').write_text(build(args.root, manifest))
    print((args.root / 'index.html').resolve())


if __name__ == '__main__':
    main()
