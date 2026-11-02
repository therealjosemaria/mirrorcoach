import copy
import hashlib
import json
import pytest
from mirrorcoach.training_segments import load_training_segments,resolve_media,decode_segment,source_time_to_section_time


def record(tmp_path):
    clip=tmp_path/'section.mp4';clip.write_bytes(b'unit fixture section bytes')
    return dict(id='s',selection_state='admitted',role='positive_demonstration',split='development',source_family='family',source_id='source',source_path='/nonexistent/Pi-original.mp4',source_sha256='b'*64,source_duration=200,start=101,end=103,exercise='bodyweight_squat',variant='ordinary',phase='movement_episode',visible_applicability='Reviewed target in example',requested_intent='movement_coaching',target=dict(activity='squat',intent='movement_coaching',cue=None),section_media=dict(path=str(clip),sha256=hashlib.sha256(clip.read_bytes()).hexdigest(),source_sha256='b'*64,source_start=99.98,source_end=105,duration_seconds=5,source_time_mapping=dict(video_offset_seconds=100,audio_offset_seconds=99.98,max_frame_mapping_error_seconds=.02)))


def test_clip_hash_without_original_and_stream_offsets(tmp_path):
    r=record(tmp_path);p=tmp_path/'rows.jsonl';p.write_text(json.dumps(r)+'\n')
    assert load_training_segments(p,require_sections=True)==[r]
    m=resolve_media(r);assert (m['start'],m['end'])==(1,3)
    assert source_time_to_section_time(r,101)==1
    assert source_time_to_section_time(r,101,stream='audio')==pytest.approx(1.02)
    del r['section_media']['source_time_mapping']['audio_offset_seconds']
    with pytest.raises(ValueError):source_time_to_section_time(r,101,stream='audio')


@pytest.mark.parametrize('change',['wrong_source','missing_offset','out_of_clip','out_of_provenance','no_section'])
def test_reject_ambiguous_or_outside_mapping(tmp_path,change):
    r=record(tmp_path)
    if change=='wrong_source':r['section_media']['source_sha256']='c'*64
    if change=='missing_offset':del r['section_media']['source_time_mapping']['video_offset_seconds']
    if change=='out_of_clip':r['section_media']['duration_seconds']=2
    if change=='out_of_provenance':r['section_media']['source_start']=102
    if change=='no_section':del r['section_media']
    with pytest.raises(ValueError):resolve_media(r,require_sections=True)


def test_decoder_seeks_clip_relative_and_returns_source_times(tmp_path,monkeypatch):
    r=record(tmp_path);calls=[]
    def fake(command,**kw):
        calls.append(command)
        if command[0]=='ffprobe':return json.dumps({'streams':[{'width':2,'height':2}]})
        return b'\0'*(16*16*3*8)
    monkeypatch.setattr('mirrorcoach.training_segments.subprocess.check_output',fake)
    v=decode_segment(r,num_frames=8,max_side=16)
    command=calls[-1]
    assert command[command.index('-ss')+1]=='1'
    assert command[command.index('-seek_timestamp')+1]=='1'
    assert command[command.index('-i')+1]==r['section_media']['path']
    assert '/nonexistent/Pi-original.mp4' not in command
    assert v['nominal_source_times'][0]==pytest.approx(101.125)
    assert v['nominal_media_times'][0]==pytest.approx(1.125)
    assert v['source_to_media_offset_seconds']==100


def test_corrupt_section_cannot_load(tmp_path):
    r=record(tmp_path);p=tmp_path/'rows.jsonl';p.write_text(json.dumps(r)+'\n')
    (tmp_path/'section.mp4').write_bytes(b'changed')
    with pytest.raises(ValueError,match='hash mismatch'):load_training_segments(p,require_sections=True)


def test_final_test_alias_cannot_be_loaded(tmp_path):
    r=record(tmp_path);r['split']='final_test';p=tmp_path/'rows.jsonl';p.write_text(json.dumps(r)+'\n')
    with pytest.raises(ValueError):load_training_segments(p,split='final_test',require_sections=True)


def test_b_preflight_exact_authority_and_no_pressure(tmp_path):
    from mirrorcoach.clipped_training import load_section_packet
    r=record(tmp_path);r['split']='train';p=tmp_path/'rows.jsonl';p.write_text(json.dumps(r)+'\n')
    a=tmp_path/'authority.json';a.write_text(json.dumps({'roles':[dict(source_id='source',source_family_id='family',sha256='b'*64,assigned_role='training_pool')]}));h=hashlib.sha256(a.read_bytes()).hexdigest()
    assert load_section_packet(p,a,expected_authority_sha256=h)==[r]
    with pytest.raises(ValueError):load_section_packet(p,a,expected_authority_sha256='c'*64)
    r['task']='pressure';p.write_text(json.dumps(r)+'\n')
    with pytest.raises(ValueError,match='pressure'):load_section_packet(p,a,expected_authority_sha256=h)
    r.pop('task');r['source_sha256']='d'*64;r['section_media']['source_sha256']='d'*64;p.write_text(json.dumps(r)+'\n')
    with pytest.raises(ValueError,match='authority'):load_section_packet(p,a,expected_authority_sha256=h)


def test_bind_pi_receipt_preserves_source_coordinates_and_record(tmp_path):
    from mirrorcoach.clipped_training import attach_section_receipt
    r=record(tmp_path);media=r.pop('section_media');original=copy.deepcopy(r)
    receipt=dict(source_id='source',source_sha256=r['source_sha256'],section_sha256=media['sha256'],source_start=media['source_start'],source_end=media['source_end'],duration_seconds=media['duration_seconds'],source_time_mapping=media['source_time_mapping'],decode_ok=True)
    out=attach_section_receipt(r,receipt,media['path'])
    assert r==original and (out['start'],out['end'])==(101,103)
    assert resolve_media(out)['start']==1
    receipt['source_id']='other'
    with pytest.raises(ValueError):attach_section_receipt(r,receipt,media['path'])
