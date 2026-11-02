import json

import pytest

from mirrorcoach.visual_review import feet_unobservable,parse_review
from scripts.prepare_squat_visual_review import bounding_box,union_box


def report():
    return {'posture':{'state':'controlled','observation':'Torso moves with the legs.','evidence_frames':[1,2,3]},
            'knee_range':{'state':'consistent','observation':'Knees bend then extend.','evidence_frames':[1,2,3]},
            'foot_position':{'state':'unclear','toe_direction':'unclear','observation':'Shoes obscured.','evidence_frames':[1]},
            'foot_contact':{'image_left_foot':'unclear','image_right_foot':'unclear','same_visible_surface':'unclear','surface_geometry':'unclear','observation':'Floor contact hidden.','evidence_frames':[1,2,3]},
            'pt_cues':[{'component':'posture','text':'Keep your chest steady as you sit down.','evidence_frames':[1,2]}],'limitations':['Contact is hidden.']}


def test_structured_evidence_and_hidden_feet_are_distinct_from_planted():
    data=parse_review(json.dumps(report()),[1,2,3]);assert feet_unobservable(data)
    data['foot_contact']['image_left_foot']='appears_planted';assert not feet_unobservable(data)
    data['pt_cues'][0]['evidence_frames']=[9]
    with pytest.raises(ValueError):parse_review(json.dumps(data),[1,2,3])


def test_invalid_foot_state_and_unframed_cue_are_rejected():
    data=report();data['foot_contact']['same_visible_surface']='definitely_same_pressure'
    with pytest.raises(ValueError):parse_review(json.dumps(data),[1,2,3])
    data=report();data['pt_cues'][0]['evidence_frames']=[]
    with pytest.raises(ValueError):parse_review(json.dumps(data),[1,2,3])


def test_crop_stays_inside_image_and_has_explicit_fallback():
    points=[[.05,.95,0.,.9],[.2,1.,0.,.9]]
    x1,y1,x2,y2=bounding_box(points,[0,1],100,100)
    assert 0<=x1<x2<=100 and 0<=y1<y2<=100
    assert bounding_box([],[],100,100,fallback=(0,60,100,100))==(0,60,100,100)
    assert union_box([(1,2,10,20),(4,1,12,18)])==(1,1,12,20)
