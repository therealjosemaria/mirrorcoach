"""Render short source-clock coaching candidates and an explicit failure review."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import shutil
import subprocess


def cue_events(events, source):
    return [{'seconds': e['clock'], **c} for e in events if e['source'] == source and e['status'] == 'compiled'
            for c in e['session']['pt_cues']]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('evaluation', 'manifest', 'output-dir'):
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args(); evaluation = json.loads(a.evaluation.read_text()); manifest = json.loads(a.manifest.read_text())
    a.output_dir.mkdir(parents=True, exist_ok=True)
    work = a.output_dir.parent / 'speech'; work.mkdir(exist_ok=True)
    receipts = []; cards = []
    for item in manifest:
        source = str(a.manifest.parent / (item['id'] + '.mp4')); path = Path(source)
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['source']['sha256']:
            raise ValueError('Source video identity mismatch')
        cues = cue_events(evaluation['events'], source)
        output = a.output_dir / (item['id'] + '-coaching.mp4')
        command = ['/opt/homebrew/bin/ffmpeg', '-v', 'error', '-y', '-i', source]
        lengths = []
        for i, cue in enumerate(cues):
            text = work / (item['id'] + f'-{i}.txt'); text.write_text(cue['text'])
            sound = text.with_suffix('.aiff')
            subprocess.run(['/usr/bin/say', '-r', '175', '-f', str(text), '-o', str(sound)], check=True, capture_output=True)
            length = float(subprocess.check_output(['/opt/homebrew/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', str(sound)]))
            if length <= 0: raise ValueError('Empty speech')
            lengths.append(length); command += ['-i', str(sound)]
        if any(c['seconds'] + d > nxt['seconds'] for c, d, nxt in zip(cues, lengths, cues[1:])):
            raise ValueError('Measured speech overlaps; do not render simultaneous corrections')
        end = max([12.] + [c['seconds'] + d + .3 for c, d in zip(cues, lengths)])
        if cues:
            filters = [f'[{i+1}:a]adelay={round(c["seconds"]*1000)}:all=1[a{i}]' for i, c in enumerate(cues)]
            filters.append(''.join(f'[a{i}]' for i in range(len(cues))) + f'amix=inputs={len(cues)}:normalize=0[speech]')
            command += ['-filter_complex', ';'.join(filters), '-map', '0:v', '-map', '[speech]', '-vf', f'tpad=stop_mode=clone:stop_duration={max(0,end-12):.6f}',
                        '-c:v', 'libx264', '-crf', '26', '-c:a', 'aac', '-b:a', '64k', '-t', str(end), '-movflags', '+faststart', str(output)]
            subprocess.run(command, check=True, capture_output=True)
        else:
            shutil.copyfile(path, output)
        subprocess.run(['/opt/homebrew/bin/ffmpeg', '-v', 'error', '-i', str(output), '-f', 'null', '-'], check=True, capture_output=True)
        probe = json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type', '-of', 'json', str(output)]))
        if abs(float(probe['format']['duration']) - end) > .15: raise ValueError('Output duration mismatch')
        if cues and not any(s['codec_type'] == 'audio' for s in probe['streams']): raise ValueError('Speech track missing')
        rows = [e for e in evaluation['events'] if e['source'] == source]
        detail = '\n'.join(f"{e['clock']:.2f}s: " + ('REJECTED: ' + e['reason'] if e['status'] != 'compiled' else
            'proposed ' + (e['session']['narration'] or 'no new confirmed correction') + '; range state=' + e['baseline'].get('knee_range', {}).get('state', 'not assessed')) for e in rows)
        advice = ' '.join(c['text'] for c in cues) or 'No new confirmed correction delivered.'
        notes = {
            'w01': 'Original footage clips part of the shoes/floor. Several observer reports violate the schema. Apparent heel-rise detections remain withheld.',
            'w02': 'QUESTIONABLE DEPTH CUE: substantial visible knee bend conflicts with the numeric shortfall suggestion. This instruction is not accepted.',
            'w17': 'PACE CANDIDATE: slower ascent relative to the selected reference. The observer also made inconsistent contact claims and missed squat activity on two later repetitions.',
            'w19': 'REJECTED POSTURE CUE: inspected support frames do not clearly substantiate the heel-lift claim. Do not treat this recorded candidate voice as endorsed coaching.'}
        cards.append(f'<section><h2>{html.escape(item["name"])}</h2><p>{html.escape(item["role"])}; original12s, source clock retained.</p><p><strong>{html.escape(notes[item["id"]])}</strong></p><video controls preload="metadata" playsinline src="{output.name}"></video><p class="cue">Recorded candidate voice: {html.escape(advice)}</p><p>Advice is a model proposal against the selected reference, not accepted technique truth. Speech is precomputed, not live latency.</p><details><summary>All repetition outcomes and failures</summary><pre>{html.escape(detail)}</pre></details></section>')
        receipts.append({'id': item['id'], 'name': item['name'], 'output': output.name, 'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                         'bytes': output.stat().st_size, 'seconds': end, 'source_seconds': 12., 'cues': cues, 'full_decode_passed': True})
    body = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mirror PT — new-video correction test</title><style>body{background:#101820;color:#edf2f4;font:17px system-ui;max-width:920px;margin:30px auto;padding:0 18px;line-height:1.5}section{background:#1b2a35;padding:20px;margin:25px 0;border-radius:12px}video{width:100%;max-height:540px}h1,h2{line-height:1.2}.cue{color:#b4efcd;font-size:20px}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#8bd5ff}</style><h1>Mirror PT — four new recordings</h1><p><strong>REJECTED POSTURE CANDIDATE: this review contains questionable model advice so its failures can be inspected. It is not a workout instruction video.</strong></p><p>Posture and phase-specific pace, tested across entire short clips. Posture comparison remains relative to the Marine/Workout16 family. Faster is not universally wrong. Numeric measurements are kept out of speech. A last-frame hold may let a final spoken cue finish.</p>'''
    body += '<details><summary>Batch results</summary><pre>' + html.escape(json.dumps(evaluation['summary'], indent=2)) + '</pre></details>' + ''.join(cards)
    body += '<p>Attribution: David Strömbäck, Sangxia Huang, Valentin Radu, MM-Fit RGB v2, CC BY4.0. <a href="https://doi.org/10.5281/zenodo.7672767">Original source</a>. Trimmed, CFR16fps, H264; original speed retained; synthetic app narration added. No endorsement.</p><p><a href="evaluation.json">Full predictions, failures and limitations</a></p></html>'
    (a.output_dir / 'index.html').write_text(body)
    shutil.copyfile(a.evaluation, a.output_dir / 'evaluation.json')
    (a.output_dir / 'render-receipts.json').write_text(json.dumps(receipts, indent=2) + '\n')
    print(json.dumps(receipts, indent=2))


if __name__ == '__main__': main()
