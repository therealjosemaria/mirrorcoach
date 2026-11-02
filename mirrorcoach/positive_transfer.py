"""Optional offline positive-motion diagnostics; never a correctness classifier."""
import math
from collections import defaultdict

from .positive_reference import PositiveReferenceMemory, _representation, _validate_sample
from .reference import WEIGHTS

METRICS = ('four_angles', 'bilateral_mean', 'four_angles_phase_warp', 'bilateral_mean_phase_warp')


def _path(a, b, weights, warp):
    def error(i, j):
        return sum(w * (x-y)**2 for w, x, y in zip(weights, a[i], b[j])) / sum(weights)
    if not warp:
        pairs = [(i, i) for i in range(len(a))]
    else:
        # Endpoint locked, monotone, one-anchor band; phases are called separately.
        costs = {}
        for i in range(len(a)):
            for j in range(len(b)):
                if abs(i-j) > 1:
                    continue
                e = error(i, j)
                if i == j == 0:
                    costs[i, j] = (e, [(i, j)])
                else:
                    options = [costs[k] for k in ((i-1,j-1),(i-1,j),(i,j-1)) if k in costs]
                    if options:
                        value, previous = min(options, key=lambda p: p[0])
                        costs[i, j] = (value+e, previous+[(i,j)])
        pairs = costs[len(a)-1, len(b)-1][1]
    return sum(error(i,j) for i,j in pairs), len(pairs), pairs


def compare_positive_cycles(query, reference, metric='four_angles'):
    """Return common-motion distance plus uncollapsed component/timing evidence.

    Bilateral mean intentionally discards side identity only in its shape distance.
    Signed side differences, joint excursions and real timing remain separate.
    """
    if metric not in METRICS:
        raise ValueError('Unknown fixed representation')
    _validate_sample(query); _validate_sample(reference)
    if query['context'] != reference['context']:
        raise ValueError('Matched variation/loading/range context required')
    bilateral = metric.startswith('bilateral_mean'); warp = metric.endswith('phase_warp')
    qa = _representation(query, True); rb = _representation(reference, True)
    candidates = []
    for swap in (False, True):
        a = [[p[1],p[0],p[3],p[2]] for p in qa] if swap else qa
        b = rb
        if bilateral:
            a = [[(p[0]+p[1])/2, (p[2]+p[3])/2] for p in a]
            b = [[(p[0]+p[1])/2, (p[2]+p[3])/2] for p in b]
        weights = (2.,1.) if bilateral else WEIGHTS
        phases = {}; squared = 0.; count = 0; paths = {}
        for phase, indices in [('descent',range(5)), ('bottom_hold',range(5,6)), ('ascent',range(6,11))]:
            ix = list(indices)
            e,n,path = _path([a[i] for i in ix],[b[i] for i in ix],weights,warp)
            squared += e; count += n; phases[phase] = math.sqrt(e/n)
            paths[phase] = [[ix[i],ix[j]] for i,j in path]
        candidates.append({'distance_degrees':math.sqrt(squared/count),
                           'phase_distances_degrees':phases,'alignment_path':paths,
                           'orientation':'left_right_swapped' if swap else 'direct'})
    result = min(candidates,key=lambda x:x['distance_degrees'])
    def diagnostics(s):
        poses = s['poses']
        return {'signed_left_minus_right_degrees':[[p[0]-p[1],p[2]-p[3]] for p in poses],
                'four_joint_excursions_degrees':[max(p[j] for p in poses)-min(p[j] for p in poses) for j in range(4)],
                'durations_seconds':s.get('durations_seconds')}
    result.update(metric=metric, query_components=diagnostics(query), reference_components=diagnostics(reference),
                  scope='bilateral_common_motion_only_sides_retained_separately' if bilateral else 'four_estimated_joint_angles',
                  verdict='descriptive_only_no_correctness_or_corrective_action')
    return result


class TransferReferenceMemory:
    """Source-disjoint retrieval with explicit lack of independent calibration."""
    def __init__(self, samples):
        self.memory = PositiveReferenceMemory(samples)

    def describe(self, query, metric='four_angles', *, exclude_query_recording=True):
        if metric not in METRICS:
            raise ValueError('Unknown fixed representation')
        try:
            _validate_sample(query)
        except (ValueError, TypeError, KeyError) as exc:
            return {'status':'insufficient_features_or_context','reason':str(exc),'comparisons':[]}
        grouped = defaultdict(list)
        for ref in self.memory.samples:
            if ref['id'] == query['id']:
                continue
            if exclude_query_recording and (ref['source_id'] == query['source_id'] or ref['video_sha256'] == query['video_sha256']):
                continue
            if ref['context'] != query['context']:
                continue
            result = compare_positive_cycles(query,ref,metric)
            result.update(reference_id=ref['id'],reference_source_id=ref['source_id'])
            grouped[ref['source_id']].append(result)
        comparisons = [min(values,key=lambda r:r['distance_degrees']) for _,values in sorted(grouped.items())]
        if not comparisons:
            return {'status':'unsupported_context_or_no_disjoint_reference','comparisons':[]}
        return {'status':'uncalibrated_positive_similarity','comparisons':comparisons,
                'nearest':min(comparisons,key=lambda r:r['distance_degrees']),
                'support':'insufficient_independent_person_calibration_no_accept_reject_threshold',
                'corrective_action':None,'recording_disjoint':exclude_query_recording,
                'reference_recordings':len(comparisons),
                'limits':'Estimated lower-body shape only; averaging/warping cannot establish view invariance, anatomical quality or safety.'}


class ExploratoryTransferMemory(TransferReferenceMemory):
    """Explicit opt-in provisional exercise demonstrations; no quality promotion.

    The strict accepted-reference class and all existing production defaults remain
    unchanged. This bank is only a development coverage experiment.
    """
    def __init__(self, samples):
        import copy
        from types import SimpleNamespace
        if not samples or len({s['id'] for s in samples}) != len(samples):
            raise ValueError('Distinct development example IDs required')
        for sample in samples:
            _validate_sample(sample)
            if sample.get('role') == 'accepted_reference_development':
                PositiveReferenceMemory([sample])
            elif sample.get('role') == 'provisional_demonstration_development':
                if sample.get('rights_status') != 'permitted_local_reference_analysis':
                    raise ValueError('Provisional demonstration use rights unresolved')
                if (sample.get('use_scope') != 'exploratory_typical_motion_only' or
                    sample.get('quality_status') != 'exercise_label_and_visual_suitability_not_expert_validated' or
                    not sample.get('exercise_label_provenance') or not sample.get('visual_suitability_provenance')):
                    raise ValueError('Explicit provisional scope, quality and evidence required')
            else:
                raise ValueError('Only accepted or explicit provisional development examples admitted')
        self.memory = SimpleNamespace(samples=copy.deepcopy(samples))

    def describe(self, query, metric='bilateral_mean', *, exclude_query_recording=True):
        result = super().describe(query,metric,exclude_query_recording=exclude_query_recording)
        if result['comparisons']:
            examples = {s['id']:s for s in self.memory.samples}
            for row in result['comparisons']:
                ref = examples[row['reference_id']]
                row['reference_quality_role'] = ref['role']
                row['reference_quality_status'] = ref.get('quality_status','whole_clip_accepted_not_universal_safety')
            result['status'] = 'exploratory_typical_motion_similarity_only'
        result.update(bank_scope='development_only_provisional_typical_motion',
                      validated_best_practice_claim=False,person_independent_evaluation=False)
        return result
