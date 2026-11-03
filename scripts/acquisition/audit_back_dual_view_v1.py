"""Inventory only: no media cutting or changes to published packets."""
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt')
OUT = ROOT / 'runs/pi-preprocessing-b-2026-11-02/back-dual-view-feasibility-v1'
SPLIT = ROOT / 'runs/split-audit-2026-11-03/family-split-v4.json'
assert hashlib.sha256(SPLIT.read_bytes()).hexdigest() == 'd31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915'
NOTES = {
 'back-only-ucla-chest-maintenance': ('recut_required', 'Front/side camera edits inside window; isolate a continuous shot before fixing a torso ROI.'),
 'back-only-hawkes-knees-back': ('recut_required', 'Middle close shots clip shoulders/head; earlier front and final side hold may support separate shorter sections.'),
 'back-fittr-standing': ('original_frame_check_required', 'Existing crop removes lower legs/feet; inspect uncropped source at identical PTS. Camera viewpoint changes and text overlay also require review.'),
 'back-cult-profile-hold': ('not_full_body_at_existing_pts', 'Original profile framing clips lower legs/feet; a crop cannot recover them. Earlier front hold requires a newly checked window.'),
 'back-plymouth-cycle': ('not_full_body_at_existing_pts', 'Feet/lower legs clipped in selected source view. Woman is target; male coach behind her must not become torso crop target.'),
 'back-fitness4life-cycles': ('recut_required', 'Some existing selected frames clip feet. Previously checked 67.4..70.2 held interval is a candidate, not a completed paired-view section.'),
}
rows = []
parents = []
for name, expected in [('back-only-pilot-v1', 'af229febe3dd3199ca4d393e95a90dafbfd2f0c5d3683bdff66c13e01b1ca4ba'), ('back-only-expansion-v2', 'e7b4520791a8725b7cc1757fb37997dcb873b7e12a1f8ebbc30cf800113c9492')]:
    path = OUT.parent / name / 'packet.json'
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == expected
    parents.append({'path': str(path), 'sha256': digest})
    for u in json.loads(path.read_text())['units']:
        assert u['assigned_role'] == 'training_pool'
        status, note = NOTES.get(u['unit_id'], ('paired_feasible_at_reviewed_frames', 'Full person, shoulders and hips visible in all eight sampled frames; a torso ROI with movement margin is feasible.'))
        if 'canberra' in u['unit_id']:
            note += ' Full-body branch means the existing isolated center panel, not all three asynchronous panels. Only 152x272 native pixels; enlarging adds no detail. Avoid crossfade frames.'
        frames = u['training_input']['frames']
        rows.append({'unit_id': u['unit_id'], 'source_id': u['source_id'], 'family': u['family'], 'source_sha256': u['source_sha256'], 'assigned_role': u['assigned_role'], 'phase': u['target']['phase'], 'target': u['target'], 'visual_window_source_seconds': u['visual_window_source_seconds'], 'reviewed_source_pts_seconds': [f['source_pts_seconds'] for f in frames], 'existing_crop_from_original': u.get('section', {}).get('frame_crop_from_original'), 'status': status, 'evidence': note, 'contact_sheet': str(OUT / (u['unit_id'] + '.jpg')), 'contact_sheet_sha256': hashlib.sha256((OUT / (u['unit_id'] + '.jpg')).read_bytes()).hexdigest(), 'parent_packet_sha256': digest, 'dense_continuous_crop_verified': False, 'paired_frames_generated': False})
good = [r for r in rows if r['status'] == 'paired_feasible_at_reviewed_frames']
report = {'schema_version': 1, 'created_at_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'Read-only existing-training-packet visual feasibility audit; not new training admission or model result.', 'source_split_sha256': hashlib.sha256(SPLIT.read_bytes()).hexdigest(), 'parents': parents, 'existing_sections': len(rows), 'existing_sources': len({r['source_id'] for r in rows}), 'existing_publisher_families': len({r['family'] for r in rows}), 'reviewed_frames': sum(len(r['reviewed_source_pts_seconds']) for r in rows), 'status_counts': dict(Counter(r['status'] for r in rows)), 'sampled_paired_feasible_sections': len(good), 'sampled_paired_feasible_families': len({r['family'] for r in good}), 'sampled_paired_feasible_phase_counts': dict(Counter(r['phase'] for r in good)), 'checked_no_cue_sections': 0, 'validation_sections_audited': 0, 'sealed_test_processed': 0, 'paired_views_are_one_section': True, 'training_started': False, 'bulk_crops_generated': False, 'contract_pending': ['View ordering and loader representation', 'Image dimensions and total temporal/frame budget', 'Fixed per-shot versus tracked torso ROI; preserve shoulders and hips throughout', 'Validation-role source shortlist from integration owner; no training-family reuse', 'Explicit no-cue/visibility labels distinct from valid standing maintenance instructions'], 'limits': ['Eight sampled frames per existing section were visually inspected; continuous tracking/crop and intermediate frames are not yet verified.', 'Positive maintenance prescriptions do not establish observed back defects or clinical correctness.', 'Twelve training and six validation sections remain provisional targets; there is no verified six-section validation packet.'], 'units': rows}
OUT.mkdir(exist_ok=True)
path = OUT / 'inventory.json'
assert not path.exists(), 'Inventory already published; inspect before rewriting.'
path.write_text(json.dumps(report, indent=2) + '\n')
(OUT / 'inventory.sha256').write_text(hashlib.sha256(path.read_bytes()).hexdigest() + '  inventory.json\n')
print(json.dumps({k: report[k] for k in ['existing_sections', 'existing_sources', 'reviewed_frames', 'status_counts', 'sampled_paired_feasible_sections', 'sampled_paired_feasible_families', 'checked_no_cue_sections', 'validation_sections_audited']}))
