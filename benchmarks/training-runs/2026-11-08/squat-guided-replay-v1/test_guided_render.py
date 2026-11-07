import pytest
from render import choose_schedule


def inputs():
    old=[dict(message=str(i),start=i*4,duration=1,path='x') for i in range(5)]
    prompts=[dict(message=str(i),duration=1,path='x') for i in range(5)]
    motion={'events':[{'event':'lowering','source_seconds':52},{'event':'rising','source_seconds':60},{'event':'standing','source_seconds':63}],'rising_stance_evidence':{'retained_relationship':'matches'}}
    return old,prompts,motion


def test_schedules_guidance_from_observed_motion_without_overlap():
    old,prompts,motion=inputs();out=choose_schedule(old,prompts,motion,5,40)
    assert out[5]['start']==19 and out[6]['start']==25 and out[7]['start']==28
    assert all(a['start']+a['duration']+1.2<=b['start'] for a,b in zip(out,out[1:]))


def test_no_false_affirmation_if_stance_is_narrow_or_unknown():
    old,prompts,motion=inputs()
    prompts[1]['message']='Good stance. Now stand back up.'
    prompts[3]['message']='Next time, move your feet a little farther apart. Now stand up.'
    prompts[4]['message']='Now stand back up.'
    motion['rising_stance_evidence']['retained_relationship']='narrower'
    assert choose_schedule(old,prompts,motion,5,40)[6]['message']==prompts[3]['message']
    motion['rising_stance_evidence']['retained_relationship']=None
    assert choose_schedule(old,prompts,motion,5,40)[6]['message']==prompts[4]['message']
    motion['events'][1]['source_seconds']=53
    with pytest.raises(ValueError):choose_schedule(old,prompts,motion,5,40)
