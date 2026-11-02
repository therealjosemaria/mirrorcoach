"""Evidence-linked PT-style wording for offline squat reviews."""
import math

from .visual_review import CONTACT,SURFACE,SURFACE_GEOMETRY
from .review_evidence import select_numeric_measurement


def compile_review(numeric,visual):
    if numeric['video_sha256']!=visual['source_video_sha256']:raise ValueError('Numeric/visual source mismatch')
    if visual.get('parse_errors'):raise ValueError('Visual report contains parsing errors')
    observations=visual['observations'];visibility=observations['visibility'];posture=observations['posture'];feet=observations['feet']
    if visibility.get('shoes') not in ('visible','hidden','unclear') or visibility.get('floor') not in ('visible','hidden','unclear'):raise ValueError('Invalid visual-visibility state')
    if posture.get('state') not in ('controlled','visible_change','unclear'):raise ValueError('Invalid torso state')
    if feet.get('position') not in ('stable','moving','unclear') or feet.get('toes') not in ('appears_forward','appears_outward','unclear'):raise ValueError('Invalid foot-position state')
    if feet.get('image_left_contact') not in CONTACT or feet.get('image_right_contact') not in CONTACT or feet.get('same_surface') not in SURFACE or feet.get('surface_geometry') not in SURFACE_GEOMETRY:raise ValueError('Invalid contact state')
    last=visual['last_input_seconds']
    if not math.isfinite(last):raise ValueError('Finite evidence clock required')
    cycle,measurement_status=select_numeric_measurement(numeric['cycles'],last);cues=[]
    if cycle:
        g=cycle['guidance'];m=cycle['measurement'];mean=(m['features_degrees']['left_knee_bend']+m['features_degrees']['right_knee_bend'])/2
        knee={'state':g['status'],'estimated_mean_excursion_degrees':mean,'reference':g.get('reference_source_id'),'tempo_seconds':cycle['tempo_seconds']}
        if g['status']=='reference_range_reinforcement':text='Good range. Keep that knee bend controlled on your next squat.'
        elif g['status']=='reference_knee_bend_suggestion':text='On the next rep, work toward a little more knee bend within a comfortable range.'
        else:text='Keep your knee movement smooth while we compare your range with the reference.'
        cues.append({'component':'knee_range','text':text,'evidence':'Standing-relative pose measurements for the fresh tracked repetition'})
    else:
        knee={'state':'unmeasured','estimated_mean_excursion_degrees':None,'tempo_seconds':None}
        cues.append({'component':'knee_range','text':'Keep the movement smooth while I measure your range.','evidence':'No fresh emitted range measurement; this does not establish a visibility problem'})
    knee['measurement_status']=measurement_status
    if posture['state']=='controlled':text='Keep your chest steady and let your hips and knees move together.'
    elif posture['state']=='visible_change':text='Control your torso as you lower, then bring your hips and chest up together.'
    else:text='Keep your shoulders and hips in view so I can check your posture.'
    cues.append({'component':'posture','text':text,'evidence':posture['observation']})
    shoes_visible=visibility['shoes']=='visible';floor_visible=visibility['floor']=='visible'
    coverage=visual.get('source_foot_coverage');source_supported=True
    if coverage is not None:
        if coverage.get('source_video_sha256')!=numeric['video_sha256'] or coverage.get('sheet_sha256')!=visual.get('sheet_sha256'):
            raise ValueError('Foot coverage/source evidence mismatch')
        if type(coverage.get('foot_anchors_supported')) is not bool:raise ValueError('Explicit source-boundary coverage state required')
        source_supported=coverage['foot_anchors_supported']
    contradiction=not shoes_visible and any(feet[k]!='unclear' for k in ('image_left_contact','image_right_contact'))
    if not source_supported:
        foot_text='Keep both shoes and the floor in view so I can check your foot contact.'
    elif not shoes_visible:
        foot_text='Show your whole feet and the floor so I can check your base.'
    elif feet['position']=='moving':
        foot_text='Set your feet before the next rep, then keep that stance steady.'
    elif floor_visible and feet['surface_geometry']=='visible_step_or_slope':
        foot_text='Check your setup so both feet have stable support before the next rep.'
    elif floor_visible and 'visible_heel_lift' in (feet['image_left_contact'],feet['image_right_contact']):
        foot_text='Keep your heel and forefoot down as you lower, rather than rising onto your toes.'
    elif floor_visible and feet['same_surface']=='appears_same' and feet['surface_geometry']=='appears_flat_continuous':
        if feet['image_left_contact']==feet['image_right_contact']=='appears_planted':
            foot_text='Both feet look planted on the same flat surface. Keep that base steady.'
        else:foot_text='Both feet appear on the same flat surface. Keep your stance steady.'
    else:foot_text='Keep your feet steady; I need a clearer floor view to check contact.'
    cues.append({'component':'feet','text':foot_text,'evidence':feet['observation']})
    return {'source_video_sha256':numeric['video_sha256'],'last_input_seconds':last,'review_mode':'offline_retrospective',
            'posture':posture,'knee_range':knee,'foot_position':{'state':feet['position'] if shoes_visible and source_supported else 'unclear','toe_direction':feet['toes'] if shoes_visible and source_supported else 'unclear'},
            'foot_contact':{k:feet[k] if shoes_visible and floor_visible and source_supported else 'unclear' for k in ('image_left_contact','image_right_contact','same_surface','surface_geometry')},
            'source_boundary_status':'not_checked' if coverage is None else 'supported' if source_supported else 'unsupported',
            'visual_observation':feet['observation'],'contradictory_foot_evidence':contradiction,
            'pt_cues':cues,'narration':' '.join(c['text'] for c in cues),
            'limits':'Component-level experimental feedback from pose and visual estimates. Apparent floor/contact, not force/pressure or surveyed ground plane. No spinal-shape, safety or outcome validation. Offline review, not live coaching latency.'}
