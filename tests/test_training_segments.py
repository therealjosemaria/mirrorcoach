import copy
import hashlib
import json
import shutil
import subprocess
import pytest
from mirrorcoach.training_segments import validate_segment, load_training_segments, decode_segment


def sample():
 return dict(id='one',source_id='src',source_path='source.mp4',source_sha256='x',source_family='family',split='development',selection_state='admitted',role='positive_demonstration',start=2.,end=4.,source_duration=4.,exercise='squat',variant='bodyweight',phase='descent',visible_applicability='hips/knees visible',requested_intent='movement_coaching',target=dict(activity='squat',intent='movement_coaching',cue='Lower the hips.'),caption_segments=[dict(id='s1',text='Lower the hips and bend the knees.')],instruction_support=[dict(segment_id='s1',text='Lower the hips')])

@pytest.mark.parametrize('change',[{'start':4.},{'end':5.},{'start':float('nan')},{'selection_state':'unreviewed'},{'role':'excluded'},{'split':'validation'},{'target':{}},{'requested_intent':'pressure'}])
def test_reject_invalid(change):
 r=sample();r.update(change)
 with pytest.raises(ValueError):validate_segment(r)

def test_support_and_family_gates():
 r=sample()
 with pytest.raises(ValueError):validate_segment(r,heldout_families={'family'})
 r['instruction_support'][0]['text']='Keep left knee up'
 with pytest.raises(ValueError):validate_segment(r)

def test_manifest_source_identity_and_duplicate(tmp_path):
 source=tmp_path/'source';source.write_bytes(b'original');r=sample();r['source_path']=str(source);r['source_sha256']=hashlib.sha256(b'original').hexdigest();manifest=tmp_path/'rows.jsonl';manifest.write_text(json.dumps(r)+'\n');assert len(load_training_segments(manifest))==1
 source.write_bytes(b'changed')
 with pytest.raises(ValueError):load_training_segments(manifest)
 manifest.write_text((json.dumps(r)+'\n')*2)
 with pytest.raises(ValueError):load_training_segments(manifest,verify_media=False)

def test_temporal_range_not_whole_source(tmp_path):
 ffmpeg=shutil.which('ffmpeg');ffprobe=shutil.which('ffprobe')
 if not ffmpeg or not ffprobe:pytest.skip('existing ffmpeg required')
 source=tmp_path/'colors.mp4';subprocess.run([ffmpeg,'-nostdin','-n','-v','error','-f','lavfi','-i','color=red:s=32x32:r=8:d=2','-f','lavfi','-i','color=blue:s=32x32:r=8:d=2','-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0','-c:v','libx264',str(source)],check=True)
 r=sample();r['source_path']=str(source);out=decode_segment(r,num_frames=8,max_side=32,ffmpeg=ffmpeg,ffprobe=ffprobe)
 assert out['duration']==2 and len(out['frames'])==8
 for frame in out['frames']:
  assert sum(frame[2::3])/len(frame[2::3])>200 and sum(frame[0::3])/len(frame[0::3])<40
 assert all(2<=t<4 for t in out['nominal_source_times'])
