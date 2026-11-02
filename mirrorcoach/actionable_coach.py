"""Short action cues over retained component diagnostics; no spoken measurements."""
from .tempo_reference import TempoReference,valid_durations


def action(component,code,text,priority,kind,evidence):
    source_ids={'hips_back_knees_bend':['737860-descent-36','864563-descent-212','864563-during_rep-259'],
                'maintain_whole_foot':['864563-support-246','737860-support-40']}.get(code,[])
    return {'component':component,'action_id':code,'text':text,'priority':priority,'kind':kind,'evidence':evidence,'instruction_source_ids':source_ids}


def tempo_actions(observed,profile,*,frame_seconds=1/16):
    reference=TempoReference(profile).model
    if not valid_durations(observed):
        return [],{'status':'missing_or_invalid_timing','bands':None}
    if frame_seconds<=0 or frame_seconds>1:raise ValueError('Positive source-frame interval required')
    choices=[];bands={}
    for phase in ('descent','ascent','bottom_hold'):
        stats=reference['statistics'][phase];low=max(0.,stats['observed_min_seconds']-2*frame_seconds);high=stats['observed_max_seconds']+2*frame_seconds
        value=observed[phase];bands[phase]={'lower_seconds':low,'upper_seconds':high,'observed_seconds':value}
        if low<=value<=high:continue
        faster=value<low
        if phase=='descent':code='lower_slower' if faster else 'lower_quicker';text='Lower a little slower.' if faster else 'Lower a little quicker.'
        elif phase=='ascent':code='stand_slower' if faster else 'stand_quicker';text='Stand up a little slower.' if faster else 'Stand up a little quicker.'
        elif not faster:code='shorten_bottom_pause';text='Start standing up sooner after you reach the bottom.'
        else:continue
        distance=(low-value if faster else value-high)/max(stats['median_seconds'],frame_seconds)
        choices.append((distance,action('tempo',code,text,80,'reference_pace_adjustment','Outside the selected accepted-reference phase band; not a universal speed judgement')))
    selected=[max(choices,key=lambda x:x[0])[1]] if choices else []
    return selected,{'status':'reference_adjustment_proposed' if selected else 'within_reference_band','bands':bands,
                     'source_recordings':reference['source_recordings'],'source_cycles':reference['complete_cycles'],
                     'limits':'Two-frame interval allowance is proposed, not calibrated timing error. Empirical reference family, no Gaussian or population correctness claim.'}


def actionable_review(report,tempo_profile,*,max_actions=2):
    if type(max_actions) is not int or not 1<=max_actions<=2:raise ValueError('One or two spoken actions required')
    result={k:v for k,v in report.items() if k not in ('pt_cues','narration')}
    if report.get('status')=='no_squat_coaching':
        return dict(result,pt_cues=[],narration='',action_candidates=[],speech_policy='specific_actions_v1')
    candidates=[];knee=report['knee_range'];state=knee['state'];posture=report['posture'];feet=report['foot_contact']
    ready=knee.get('measurement_status')=='ready'
    if ready and state=='reference_knee_bend_suggestion':
        candidates.append(action('knee_range','increase_knee_bend','Bend your knees a little more as you lower.',90,'reference_adjustment','Fresh knee-excursion comparison against the selected supported reference'))
    elif ready and state=='reference_range_reinforcement':
        candidates.append(action('knee_range','repeat_depth','Lower to that same depth again.',30,'reinforcement','Fresh measured range matches an accepted reference pattern'))
    elif state=='separate_half_squat_context_not_compared':
        candidates.append(action('knee_range','repeat_half_depth','Stop at the same half-squat depth.',30,'reference_instruction','Explicit separate accepted half-squat target, not Marine depth'))
    if posture['state']=='controlled':
        candidates.append(action('posture','hips_back_knees_bend','Move your hips back as you bend your knees.',20,'reference_instruction','Observed coordinated squat pattern; concise hip/knee instruction adapted from source-specific trainer narration, not a spinal-shape diagnosis'))
    visible=all(feet[k]!='unclear' for k in ('image_left_contact','image_right_contact'))
    if report.get('source_boundary_status')=='unsupported' or not visible:
        candidates.append(action('feet','frame_feet_floor','Step back until both feet and the floor are visible.',70,'framing','Contact/source coverage is not supported; no planted reassurance'))
    elif 'visible_heel_lift' in (feet['image_left_contact'],feet['image_right_contact']):
        candidates.append(action('feet','heels_down','Keep your heels on the floor as you lower.',95,'reference_adjustment','Visible heel-lift proposal in a flat-support bodyweight-squat context'))
    elif feet['surface_geometry']=='visible_step_or_slope':
        candidates.append(action('feet','same_level_support','Place both feet on the same level surface.',90,'setup_instruction','Visible support difference in selected flat-support target, not all squat variations'))
    elif report['foot_position']['state']=='moving':
        candidates.append(action('feet','plant_feet','Plant your feet before starting the next squat.',90,'setup_instruction','Foot-position movement proposal'))
    elif feet['image_left_contact']==feet['image_right_contact']=='appears_planted':
        candidates.append(action('feet','maintain_whole_foot','Keep your whole foot on the floor.',10,'reinforcement','Whole-foot instruction adapted from source tripod-foot teaching; visible appearance only, no measured pressure or force'))
    if ready and report.get('reference_context')=='marine_full_squat':
        pace,diagnostics=tempo_actions(knee.get('tempo_seconds'),tempo_profile);candidates.extend(pace)
    else:diagnostics={'status':'no_supported_complete_timing','bands':None}
    candidates.sort(key=lambda c:-c['priority']);chosen=candidates[:max_actions]
    result.update(pt_cues=chosen,narration=' '.join(c['text'] for c in chosen),action_candidates=candidates,
                  tempo_action_diagnostics=diagnostics,speech_policy='specific_actions_v1',
                  language_revision='dc029_source_instruction_v2',
                  speech_limits='Experimental instruction selection, not independently approved corrective accuracy. Legacy measurements remain diagnostics; no spine shape inferred.')
    return result
