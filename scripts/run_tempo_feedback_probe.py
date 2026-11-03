"""Frozen Marine cached-feature/clock controls; no pose call or training."""
from pathlib import Path
import datetime
import hashlib
import json

from mirrorcoach.tempo_feedback import compare_tempo,conservative_reference_band,warp_phase_time
from scripts.run_dense_knee_timing import band_intervals


def main():
    out=Path('benchmarks/training-runs/2026-11-03/tempo-feedback-probe-v1')
    if (out/'replay-responses.json').exists():raise FileExistsError('No repeated probe')
    card=json.loads((out/'CARD.json').read_text());assert datetime.datetime.now(datetime.timezone.utc)<datetime.datetime.fromisoformat(card['deadline_utc'])
    packet=Path('benchmarks/private/tempo-feedback-probe-v1/verified-marine-features.json')
    raw=json.loads(packet.read_text());assert raw['source_features_sha256']==card['feature_sha256'] and len(raw['rows'])==45
    protected=Path(card['protected_contract']);contract=json.loads(protected.read_text())
    assert contract['selected_reference']['clip_sha256']==card['video_sha256']
    review=Path(card['reference_review']);assert hashlib.sha256(review.read_bytes()).hexdigest()==contract['selected_reference']['review_sha256']
    rows=[dict(source_pts_seconds=r['seconds'],projected_internal_angle_degrees=r['right_knee_degrees'],minimum_visibility=r['right_knee_visibility']) for r in raw['rows']]
    baseline=band_intervals(rows,card)
    targets={phase:conservative_reference_band(baseline[key],card['relative_tolerance']) for phase,key in [('descent','descent_between_bands_seconds'),('ascent','ascent_between_bands_seconds')]}
    def write(name,value):(out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    write('identity.json',dict(packet_sha256=hashlib.sha256(packet.read_bytes()).hexdigest(),card_sha256=hashlib.sha256((out/'CARD.json').read_bytes()).hexdigest(),protected_contract_sha256=hashlib.sha256(protected.read_bytes()).hexdigest(),review_sha256=hashlib.sha256(review.read_bytes()).hexdigest(),feature_sha256=card['feature_sha256'],runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    write('reference-band-timing.json',dict(baseline=baseline,target_bands=targets,scope='Same-geometry cached reference bands; not reviewed full-phase seconds'))
    responses=[]
    for case in card['cases']:
        transformed=[]
        for row in rows:
            t=row['source_pts_seconds']
            if case['phase']:
                start,end=card['phase_warps_use_existing_review_bounds'][case['phase']]
                t=warp_phase_time(t,start,end,case['factor'])
            transformed.append(dict(row,source_pts_seconds=t))
        settings=dict(card,maximum_crossing_bracket_width_seconds=card['maximum_crossing_bracket_width_seconds']*max(1.,case['factor']))
        timing=band_intervals(transformed,settings)
        response=compare_tempo(timing['descent_between_bands_seconds'],timing['ascent_between_bands_seconds'],targets,
                               eligible=True,match_reference_goal=True,completed_rep=True,measurement_kind='reference_band',target_kind='reference_band')
        passed=response['cue']==case['expected_cue'] and response['phase']==(case['phase'] if case['expected_cue'] else None)
        responses.append(dict(case=case,actual=response,timing=timing,passed=passed,kind='Synthetic timestamp replay of cached observed geometry; no new physical/video-speed accuracy evidence'))
        write('replay-responses.json',responses)
        if not passed:write('STOP.json',dict(reason='replay_direction_or_phase_failure',id=case['id']));return
    controls=[]
    for case in contract['frozen_cases']:
        condition=case['condition'];response=compare_tempo(condition.get('descent_interval'),condition.get('ascent_interval'),{'descent':contract['proposed_comparison']['phase_band_seconds'],'ascent':contract['proposed_comparison']['phase_band_seconds']},eligible=condition['eligible'],match_reference_goal=True,completed_rep=condition['eligible'],measurement_kind='full_phase',target_kind='full_phase')
        passed=response['cue'] in case['accepted_cues'] if case['accepted_cues'] else response['cue'] is None
        passed=passed and response['phase']==(None if case['phase']=='none' else case['phase'])
        controls.append(dict(id=case['id'],actual=response,passed=passed,kind=case['kind']))
        write('contract-responses.json',controls)
        if not passed:write('STOP.json',dict(reason='protected_contract_failure',id=case['id']));return
    write('outcome.json',dict(replay_passes=sum(r['passed'] for r in responses),replay_required=5,contract_passes=sum(r['passed'] for r in controls),contract_required=10,new_model_calls=0,training_updates=0,downloads=0,paid_compute=0,independent_video_timing_accuracy_measured=False,live_causality_validated=False,completed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))


if __name__=='__main__':main()
