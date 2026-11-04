"""One offline context-to-coaching replay from frozen cached evidence."""
import argparse
import array
import datetime
import hashlib
import json
import math
from pathlib import Path
import subprocess

from mirrorcoach.context_coaching_replay import ContextCoach
from mirrorcoach.exercise_context_teaching import offer_instruction
from mirrorcoach.hip_back_guidance import CUE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', choices=['replay', 'render'], required=True)
    args = parser.parse_args(); root = args.root
    repo = Path(__file__).resolve().parents[1]
    contract = json.loads((root/'CONTRACT.json').read_text())
    for name in ['TASK_FREEZE.json', 'CODE_LOCK.json']:
        for filename, expected in json.loads((root/name).read_text()).items():
            if sha(repo/filename) != expected:
                raise ValueError('Replay contract/input/code changed')
    old = json.loads((repo/contract['prior_policy_contract']).read_text())
    protected = dict(contract['protected_files']); protected.update(old['protected_files'])
    protected.update(json.loads((repo/old['legacy_protection_manifest']).read_text())['protected_files'])
    for filename, expected in protected.items():
        if sha(repo/filename) != expected:
            raise ValueError('Protected source/component/score changed')
    if (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(contract['started_at_utc'])).total_seconds() > contract['maximum_elapsed_seconds']:
        raise RuntimeError('Original 30-minute budget exhausted')
    private = repo/contract['private_directory']; private.mkdir(parents=True, exist_ok=True)
    write(root/(args.stage+'-attempt.json'), dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    observations = json.loads((root/'OBSERVATIONS.json').read_text())
    if args.stage == 'replay':
        # Preserve prior policy decisions individually; no source/model rerun.
        for case in old['cases']:
            prediction = offer_instruction(case['context'], observations[case['observation_id']]['raw_visual_observation'])
            if prediction['eligible'] != case['expected_eligible'] or prediction['cue'] != case['expected_cue']:
                raise RuntimeError('Prior eligibility case regression')
        coach = ContextCoach(); rows = []; active_observation = None
        for event in json.loads((root/'EVENTS.json').read_text()):
            supplied = dict(event)
            if event['kind'] == 'observation':
                record = observations[event['observation_id']]
                if max(x['source_pts_seconds'] for x in record['raw_inputs']) > contract['source_start_seconds']+event['timestamp']+1e-6:
                    raise ValueError('Future evidence is not allowed')
                for item in record['raw_inputs']:
                    if sha(repo/item['path']) != item['sha256']:
                        raise ValueError('Cached raw evidence changed')
                supplied['visual_observation'] = record['raw_visual_observation']
                active_observation = event['observation_id']
            row = coach.update(supplied); row['observation_id'] = active_observation
            if row['candidate']['visual_observation'] != observations[active_observation]['raw_visual_observation']:
                raise RuntimeError('Observation changed during replay')
            expected_eligible = .5 <= row['timestamp'] < 7.
            if row['candidate']['eligible'] != expected_eligible:
                write(root/'failed-trace.json', rows+[row])
                raise RuntimeError('Raw context eligibility failed; silence guard cannot hide it')
            rows.append(row)
        deliveries = [row['delivery'] for row in rows if row['delivery'] is not None]
        passed = (len(deliveries) == 1 and deliveries[0]['cue'] == CUE and
                  contract['squat_active_window'][0] <= deliveries[0]['timestamp'] < contract['squat_active_window'][1])
        write(root/'trace.json', rows); write(root/'deliveries.json', deliveries)
        write(root/'BEHAVIOR.json', dict(passed=passed, delivered_count=len(deliveries),
                                         events=len(rows), raw_eligibility_correct=len(rows),
                                         old_policy_cases_preserved=9, observations_unchanged=True,
                                         pose_language_model_calls=0, training_updates=0))
        if not passed:
            raise RuntimeError('Frozen behavior failed; no render')
        print(json.dumps(dict(passed=True, deliveries=deliveries, events=len(rows))))
        return
    if not json.loads((root/'BEHAVIOR.json').read_text())['passed']:
        raise ValueError('Accepted behavior required before speech/render')
    rows = json.loads((root/'trace.json').read_text())
    deliveries = json.loads((root/'deliveries.json').read_text())
    if len(deliveries) != 1:
        raise ValueError('Exactly one delivery required')
    delivery = deliveries[0]; voice = private/'cue-once.aiff'; output = private/'healthfx-context-one-cue.mp4'
    if voice.exists() or output.exists():
        raise FileExistsError('No repeated speech/render job')
    subprocess.run(['/usr/bin/say', '-v', 'Samantha', '-r', '180', '-o', str(voice), delivery['cue']], check=True)
    probe = lambda path: json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], text=True))
    seconds = float(probe(voice)['format']['duration']); delay = delivery['timestamp']
    if not 0 < seconds or delay+seconds >= contract['squat_active_window'][1]:
        raise ValueError('Speech must finish within the known exercise window')
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 22)
    small = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 18)
    frames = []
    for info in contract['source_frames']:
        if sha(repo/info['path']) != info['sha256']:
            raise ValueError('Source frame changed')
        frames.append(Image.open(repo/info['path']).convert('RGB').resize((768,384)))
    width, height = contract['video_size']; fps = contract['fps']; duration = contract['duration_seconds']
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-threads', '2', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{width}x{height}', '-r', str(fps), '-i', 'pipe:0', '-i', str(voice),
               '-filter_complex', f'[1:a]adelay={delay*1000}:all=1,apad[a]', '-map', '0:v', '-map', '[a]',
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '28', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
               '-b:a', '64k', '-t', str(duration), '-movflags', '+faststart', str(output)]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    for index in range(int(duration*fps)):
        t = index/fps
        row = max((r for r in rows if r['timestamp'] <= t), key=lambda r:r['timestamp'])
        fidx = max(i for i, info in enumerate(contract['source_frames']) if info['replay_time'] <= t)
        canvas = Image.new('RGB', (width,height), '#131b25'); canvas.paste(frames[fidx], (96,76))
        draw = ImageDraw.Draw(canvas)
        draw.text((18,12), 'Healthfx | Body Squat — CACHED-EVIDENCE REPLAY (12s)', font=font, fill='white')
        draw.text((18,43), 'Scripted selection/set events; held source frames; no automatic recognition', font=small, fill='#bfc9d4')
        context = row['context']; label = context['exercise'] or 'not selected'
        draw.text((18,470), f"Replay {t:04.1f}s | Context: {label} / {context['window']}", font=small, fill='white')
        draw.text((18,497), f"Last cached pose: {row['candidate']['visual_observation']['phase']} | Source frame {contract['source_frames'][fidx]['source_pts_seconds']:.3f}s", font=small, fill='#bfc9d4')
        if delay <= t < delay+seconds:
            draw.rectangle((12,528,width-12,588), fill='#194d38')
            draw.text((24,545), 'DELIVERED ONCE: '+delivery['cue'], font=font, fill='white')
        else:
            status = 'No cue before selection' if t < delay else 'Cue complete — no repeats' if t < 7 else 'Exercise ended/changed — squat advice off'
            draw.text((18,550), status, font=font, fill='#bfc9d4')
        if index == int(fps):
            canvas.save(private/'preview.png')
        encoder.stdin.write(canvas.tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError('Video encoding failed')
    data = probe(output)
    if {s['codec_type'] for s in data['streams']} != {'video','audio'} or abs(float(data['format']['duration'])-duration) > .12:
        raise ValueError('Replay audio/video output invalid')
    if output.stat().st_size > contract['maximum_video_bytes']:
        raise ValueError('Video exceeds frozen storage cap')
    pcm = array.array('h', subprocess.check_output(['ffmpeg','-v','error','-i',str(output),'-f','s16le','-ac','1','-ar','16000','pipe:1']))
    region = pcm[int((delay+.1)*16000):int((delay+seconds-.1)*16000)]
    rms = math.sqrt(sum(x*x for x in region)/len(region))
    if rms < 100:
        raise ValueError('Speech output is empty/inaudible signal')
    if max(abs(x) for x in pcm[int(7.2*16000):]) > 30:
        raise ValueError('Audio persists after the exercise ended')
    write(root/'RENDER.json', dict(output=str(output.resolve()),sha256=sha(output),bytes=output.stat().st_size,
                                  preview=str((private/'preview.png').resolve()),preview_sha256=sha(private/'preview.png'),
                                  audio=str(voice.resolve()),audio_sha256=sha(voice),local_system_speech_renders=1,
                                  pose_language_model_calls=0,speech_seconds=seconds,delay_seconds=delay,
                                  speech_rms_pcm16=rms,source_frames_held=True,scripted_context=True,probe=data))
    print(json.dumps(dict(output=str(output.resolve()),bytes=output.stat().st_size,speech_seconds=seconds,local_speech_renders=1)))


if __name__ == '__main__':
    main()
