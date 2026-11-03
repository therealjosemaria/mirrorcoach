"""Phase-aligned positive component exemplars; descriptive, never corrective."""
import copy
import math
from collections import defaultdict
import numpy as np
from .articulated_pose import SCHEMA_VERSION
from .positive_reference import PHASES, _validate_sample
from .positive_transfer import ExploratoryTransferMemory
from .tempo_reference import valid_durations

COMPONENTS={
 'torso_pelvis_axis_angles':(2,'degrees',False),
 'torso_thigh_coordination':(3,'degrees',False),
 'pelvis_centered_scaled_joint_offsets':(24,'estimated_leg_length_units_camera_axes',True),
 'stance_and_knee_spans':(2,'estimated_leg_length_units',False),
 'shank_foot_direction_angles':(3,'degrees_not_clinical_ankle_dorsiflexion',False),
 'elbow_angles':(2,'degrees',False)}
MODEL_KIND='exploratory_positive_component_trajectories_v1'


def align_components(times,arrays,sample,*,generated_at,max_gap=.25):
    """Align only fully observed completed intervals; never fill absent evidence."""
    times=np.asarray(times,dtype=float);anchors=np.asarray(sample['anchor_times_seconds'],dtype=float)
    if times.ndim!=1 or len(times)<2 or not np.isfinite(times).all() or np.any(np.diff(times)<=0):
        raise ValueError('Increasing finite source times required')
    if anchors.shape!=(11,) or not np.isfinite(anchors).all() or np.any(np.diff(anchors)<0) or anchors[0]>=anchors[-1] or sample['phase_names']!=list(PHASES):
        raise ValueError('Compatible ordered eleven phase anchors required')
    expected_durations={'descent':anchors[4]-anchors[0],'bottom_hold':anchors[6]-anchors[4],'ascent':anchors[10]-anchors[6],'total':anchors[-1]-anchors[0]}
    if not valid_durations(sample.get('durations_seconds')) or any(abs(sample['durations_seconds'][k]-v)>1e-6 for k,v in expected_durations.items()):
        raise ValueError('Phase anchors and real durations disagree')
    if abs(anchors[5]-(anchors[4]+anchors[6])/2)>1e-8:
        raise ValueError('Bottom anchor must match the fixed phase protocol')
    if not isinstance(generated_at,(int,float)) or isinstance(generated_at,bool) or not math.isfinite(generated_at) or not 0<=anchors[-1]<=generated_at or generated_at-anchors[-1]>.75:
        raise ValueError('Fresh completed past-only cycle required')
    if not math.isfinite(max_gap) or max_gap<=0:raise ValueError('Positive gap limit required')
    in_bounds=anchors[0]>=times[0] and anchors[-1]<=times[-1]
    left=max(0,int(np.searchsorted(times,anchors[0],side='right'))-1)
    right=min(len(times)-1,int(np.searchsorted(times,anchors[-1],side='left')))
    gap_ok=bool(in_bounds and np.all(np.diff(times[left:right+1])<=max_gap))
    result={}
    for name,(dimensions,units,needs_frame) in COMPONENTS.items():
        item={'status':'unsupported','units':units,'coordinate_frame_id':None,'values':None,'minimum_visibility':None}
        result[name]=item
        if not gap_ok:item['reason']='source_bounds_or_gap';continue
        required=[name+'__values',name+'__valid',name+'__visibility']
        if any(k not in arrays for k in required):item['reason']='missing_feature_group';continue
        values=np.asarray(arrays[required[0]],dtype=float);mask=np.asarray(arrays[required[1]],dtype=bool);visibility=np.asarray(arrays[required[2]],dtype=float)
        if values.shape!=(len(times),dimensions) or mask.shape!=times.shape or visibility.shape!=times.shape:
            raise ValueError('Component shape mismatch: '+name)
        interval=slice(left,right+1)
        valid=bool(mask[interval].all() and np.isfinite(values[interval]).all() and np.isfinite(visibility[interval]).all() and np.all((visibility[interval]>=.6)&(visibility[interval]<=1)))
        if not valid:item['reason']='incomplete_component_support';continue
        poses=np.stack([np.interp(anchors,times,values[:,j]) for j in range(dimensions)],axis=1)
        if not np.isfinite(poses).all():raise ValueError('Unsupported interpolation')
        item.update(status='supported',reason=None,values=poses.tolist(),minimum_visibility=float(visibility[interval].min()),
                    coordinate_frame_id=sample.get('registered_coordinate_frame_id') if needs_frame else None)
    return result


def _component(entry,name):
    if not isinstance(entry,dict) or entry.get('status')!='supported':return None
    dimensions,units,_=COMPONENTS[name]
    if entry.get('units')!=units:raise ValueError('Component units mismatch: '+name)
    values=np.asarray(entry.get('values'),dtype=float)
    confidence=entry.get('minimum_visibility')
    if values.shape!=(11,dimensions) or not np.isfinite(values).all():raise ValueError('Invalid component trajectory: '+name)
    if not isinstance(confidence,(int,float)) or isinstance(confidence,bool) or not math.isfinite(confidence) or not .6<=confidence<=1:
        raise ValueError('Invalid component visibility')
    return values


class ComponentReferenceMemory:
    """Retain actual positive modes; source exclusion and component-local support."""
    def __init__(self,samples):
        admitted=ExploratoryTransferMemory(samples)  # Existing quality/rights guard.
        self.samples=copy.deepcopy(admitted.memory.samples)
        identity={}
        for sample in self.samples:
            if not sample.get('recording_group') or sample.get('component_schema_version')!=SCHEMA_VERSION:
                raise ValueError('Recording group and compatible feature schema required')
            previous=identity.setdefault(sample['video_sha256'],sample['recording_group'])
            if previous!=sample['recording_group']:raise ValueError('Video hash split across recording groups')
            if set(sample.get('components',{}))!=set(COMPONENTS):raise ValueError('All components must explicitly state support')
            for name in COMPONENTS:_component(sample['components'][name],name)

    def export(self):
        return {'model_kind':MODEL_KIND,'component_schema_version':SCHEMA_VERSION,'samples':copy.deepcopy(self.samples),
                'scope':'Exploratory positive/provisional development resemblance; no global quality score, cutoff or corrective verdict.'}

    @classmethod
    def load(cls,artifact):
        if artifact.get('model_kind')!=MODEL_KIND or artifact.get('component_schema_version')!=SCHEMA_VERSION:raise ValueError('Unknown component model schema')
        return cls(artifact['samples'])

    def describe(self,query):
        try:
            _validate_sample(query)
            if not query.get('recording_group'):raise ValueError('Query recording group required')
        except (ValueError,KeyError,TypeError) as exc:
            return {'status':'insufficient_query_evidence','reason':str(exc),'components':{},'corrective_action':None}
        blocked_groups={query['recording_group']}
        blocked_groups.update(s['recording_group'] for s in self.samples if s['video_sha256']==query['video_sha256'] or s['source_id']==query['source_id'] or s['id']==query['id'])
        refs=[s for s in self.samples if s['recording_group'] not in blocked_groups and s['context']==query['context']]
        # Canonical grouping protects the legacy diagnostic from renamed derivatives.
        baseline_refs=copy.deepcopy(refs)
        for s in baseline_refs:s['source_id']=s['recording_group']
        baseline=ExploratoryTransferMemory(baseline_refs).describe(query,'bilateral_mean') if baseline_refs else {'status':'unsupported_context_or_no_disjoint_reference','comparisons':[]}
        outputs={}
        for name,(_,units,needs_frame) in COMPONENTS.items():
            output={'status':'unsupported_query_component','units':units,'comparisons':[]};outputs[name]=output
            if query.get('component_schema_version')!=SCHEMA_VERSION:output['reason']='incompatible_component_schema';continue
            entry=query.get('components',{}).get(name)
            try:a=_component(entry,name)
            except (ValueError,TypeError) as exc:output['reason']=str(exc);continue
            if a is None:output['reason']=(entry or {}).get('reason','missing_component');continue
            if needs_frame and not entry.get('coordinate_frame_id'):
                output.update(status='unsupported_coordinate_frame',reason='Camera-axis offsets need a shared registered frame');continue
            grouped=defaultdict(list)
            for reference in refs:
                other=reference['components'][name];b=_component(other,name)
                if b is None:continue
                if needs_frame and other.get('coordinate_frame_id')!=entry['coordinate_frame_id']:continue
                errors=np.mean((a-b)**2,axis=1)
                candidate={'reference_id':reference['id'],'reference_source_id':reference['source_id'],'reference_recording_group':reference['recording_group'],
                           'distance_native_units':float(np.sqrt(errors.mean())),
                           'phase_distances_native_units':{phase:float(np.sqrt(errors[np.array(PHASES)==phase].mean())) for phase in dict.fromkeys(PHASES)},
                           'minimum_estimated_visibility':min(entry['minimum_visibility'],other['minimum_visibility']),
                           'reference_quality_role':reference['role'],'reference_quality_status':reference.get('quality_status','whole_clip_accepted_not_universal_safety')}
                grouped[reference['recording_group']].append(candidate)
            comparisons=[min(values,key=lambda r:r['distance_native_units']) for _,values in sorted(grouped.items())]
            if not comparisons:
                output.update(status='no_supported_disjoint_reference',reason='Context, recording, feature or frame support unavailable');continue
            output.update(status='component_resemblance_only',comparisons=comparisons,nearest=min(comparisons,key=lambda r:r['distance_native_units']),
                          reference_recordings=len(comparisons),visibility_is_not_accuracy=True)
        return {'status':'exploratory_component_reference_descriptions','components':outputs,'baseline_lower_body':baseline,
                'timing_seconds':copy.deepcopy(query.get('durations_seconds')),'corrective_action':None,'global_quality_score':None,
                'limits':'Completed-cycle generated-phase alignment. No anatomical cause, correctness, safety or calibrated action inferred. Components keep native units; monocular view/body estimates remain uncertain.'}
