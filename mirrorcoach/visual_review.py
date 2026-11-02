"""Schema and evidence checks for experimental multi-component visual reports."""
import json

STATES={
    'posture':{'controlled','visible_change','unclear'},
    'knee_range':{'consistent','variable','unclear'},
    'foot_position':{'stable','moving','unclear'},
}
CONTACT={'appears_planted','visible_heel_lift','unclear'}
SURFACE={'appears_same','visibly_different','unclear'}
SURFACE_GEOMETRY={'appears_flat_continuous','visible_step_or_slope','unclear'}


def parse_review(text,frame_ids):
    value=text.strip()
    if value.startswith('```'):
        value=value.split('\n',1)[1].rsplit('```',1)[0].strip()
    report=json.loads(value);allowed=set(frame_ids)
    def evidence(item):
        ids=item.get('evidence_frames')
        if not isinstance(ids,list) or any(type(i) is not int or i not in allowed for i in ids):raise ValueError('Invalid frame evidence')
        if not isinstance(item.get('observation'),str) or not item['observation'].strip():raise ValueError('Missing visual observation')
    for component,states in STATES.items():
        item=report[component];evidence(item)
        if item.get('state') not in states:raise ValueError('Unsupported observation state')
    feet=report['foot_contact'];evidence(feet)
    if feet.get('image_left_foot') not in CONTACT or feet.get('image_right_foot') not in CONTACT or feet.get('same_visible_surface') not in SURFACE:raise ValueError('Unsupported contact/surface state')
    if feet.get('surface_geometry') not in SURFACE_GEOMETRY:raise ValueError('Unsupported surface-geometry state')
    if report['foot_position'].get('toe_direction') not in ('appears_forward','appears_outward','unclear'):raise ValueError('Unsupported toe-direction state')
    cues=report['pt_cues']
    if not isinstance(cues,list) or not 1<=len(cues)<=4:raise ValueError('One to four brief PT cues required')
    for cue in cues:
        if cue.get('component') not in (*STATES,'foot_contact') or not isinstance(cue.get('text'),str) or not 2<=len(cue['text'].split())<=22:raise ValueError('Invalid PT cue')
        if not isinstance(cue.get('evidence_frames'),list) or not cue['evidence_frames'] or any(type(i) is not int or i not in allowed for i in cue['evidence_frames']):raise ValueError('Cue needs actual frame references')
    if not isinstance(report.get('limitations'),list):raise ValueError('Limitations list required')
    return report


def feet_unobservable(report):
    feet=report['foot_contact']
    return (feet['image_left_foot']=='unclear' and feet['image_right_foot']=='unclear'
            and feet['same_visible_surface']=='unclear' and feet['surface_geometry']=='unclear' and report['foot_position']['state']=='unclear')
