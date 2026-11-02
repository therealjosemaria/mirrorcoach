from scripts.build_coaching_transfer_review import cue_events


def test_review_voice_uses_only_delivered_source_specific_corrections():
    cue = {'text': 'Lower a little slower.', 'action_id': 'lower_slower'}
    events = [{'source': 'a', 'clock': 4., 'status': 'compiled', 'session': {'pt_cues': [cue]}},
              {'source': 'a', 'clock': 6., 'status': 'rejected_observation'},
              {'source': 'b', 'clock': 2., 'status': 'compiled', 'session': {'pt_cues': [cue]}}]
    assert cue_events(events, 'a') == [{'seconds': 4., **cue}]
    assert cue_events(events, 'missing') == []
