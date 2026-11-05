"""Family-balanced static posture references; no perception or universal form claim."""
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

POSITIONS = ('standing', 'bottom', 'neutral')


def _quantile(values, q):
    values = sorted(values)
    if not values:
        raise ValueError('Quantile needs values')
    p = (len(values)-1)*q
    lo, hi = math.floor(p), math.ceil(p)
    return values[lo]+(values[hi]-values[lo])*(p-lo)


def _finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _family_quantile(rows, feature, q):
    """Pooled weighted empirical-CDF quantile; each family has total mass one.

    Return the smallest value whose cumulative mass reaches q of total mass.
    Fraction weights avoid changing boundary decisions through floating rounding.
    """
    counts = {}
    for row in rows:counts[row['family']] = counts.get(row['family'], 0)+1
    threshold = Fraction(str(q))*len(counts)
    cumulative = Fraction(0)
    for row in sorted(rows, key=lambda r:r['features'][feature]):
        cumulative += Fraction(1, counts[row['family']])
        if cumulative >= threshold:return row['features'][feature]
    raise ValueError('Empty weighted quantile')


def _union(intervals):
    result = []
    for lo, hi in sorted(intervals):
        if result and lo <= result[-1][1]:
            result[-1][1] = max(result[-1][1], hi)
        else:
            result.append([lo, hi])
    return result


class ReferencePostureModel:
    """Fit accepted examples, calibrate once on disjoint training-pool families.

    Input features are supplied normalized lower-body geometry. Torso angle is
    never appended to retrieval features. Context is an exact admitted profile,
    not automatically recognized. Position and posture APIs are separate.
    """

    def __init__(self, feature_names, neighbours=3, minimum_fit_families=8,
                 minimum_calibration_families=4):
        if (not feature_names or len(set(feature_names)) != len(feature_names)
                or any(not isinstance(n, str) or not n or 'torso' in n.lower() for n in feature_names)):
            raise ValueError('Named lower-body features, excluding torso, required')
        if neighbours != 3 or minimum_fit_families < 3 or minimum_calibration_families < 1:
            raise ValueError('Three neighbours and valid family minima required')
        self.feature_names = list(feature_names)
        self.neighbours = neighbours
        self.minimum_fit_families = minimum_fit_families
        self.minimum_calibration_families = minimum_calibration_families
        self.rows = None
        self.scaling = None
        self.calibration = None

    def _validate(self, row, labelled=False):
        if not isinstance(row.get('context'), str) or not row['context']:
            raise ValueError('Explicit comparable context required')
        features = row.get('features')
        if not isinstance(features, (list, tuple)) or len(features) != len(self.feature_names) or not all(map(_finite, features)):
            raise ValueError('Finite correctly sized feature vector required')
        if labelled:
            if row.get('source_role') != 'training_pool':
                raise ValueError('Only training-pool sources may fit/calibrate')
            if row.get('position') not in POSITIONS:
                raise ValueError('Explicit static-position label required')
            for key in ('id', 'source_id', 'family'):
                if not isinstance(row.get(key), str) or not row[key]:
                    raise ValueError('Nonempty source identities required')
        sensitivity = row.get('sensitivity_degrees', 0.)
        if not _finite(sensitivity) or sensitivity < 0:
            raise ValueError('Nonnegative finite sensitivity required')
        if row.get('position') == 'bottom' or 'torso_degrees' in row:
            angle = row.get('torso_degrees')
            minimum = 0 if row.get('position') == 'bottom' else -90
            if not _finite(angle) or not minimum <= angle < 90:
                raise ValueError('Finite admitted forward torso inclination required')
            if row.get('position') == 'bottom':
                bounds = row.get('torso_interval', [angle, angle])
                if (len(bounds) != 2 or not all(map(_finite, bounds))
                        or not 0 <= bounds[0] <= angle <= bounds[1] < 90):
                    raise ValueError('Ordered accepted interval containing angle required')

    def fit(self, rows):
        if self.rows is not None:
            raise ValueError('One fit only; create a new declared candidate')
        rows = deepcopy(list(rows))
        for row in rows:
            self._validate(row, True)
        if len({r['id'] for r in rows}) != len(rows):
            raise ValueError('Duplicate example IDs')
        if len({r['family'] for r in rows}) < self.minimum_fit_families:
            raise ValueError('Insufficient fit families')
        scaling = []
        for i in range(len(self.feature_names)):
            centre = _family_quantile(rows, i, .5)
            spread = _family_quantile(rows, i, .75)-_family_quantile(rows, i, .25)
            scaling.append(dict(centre=centre, spread=spread, active=spread > 1e-12))
        if not any(s['active'] for s in scaling):
            raise ValueError('No varying retrieval features')
        self.rows, self.scaling = rows, scaling
        return self

    def _neighbours(self, query, position=None):
        if self.rows is None:
            raise ValueError('Model not fitted')
        self._validate(query)
        by_family = {}
        for row in self.rows:
            if (row['context'] != query['context'] or row['family'] == query.get('family')
                    or position is not None and row['position'] != position):
                continue
            delta = [(a-b)/s['spread'] for a,b,s in zip(query['features'],row['features'],self.scaling) if s['active']]
            distance = math.sqrt(sum(x*x for x in delta)/len(delta))
            item = dict(id=row['id'], source_id=row['source_id'], family=row['family'],
                        position=row['position'], distance=distance, row=row)
            previous = by_family.get(row['family'])
            if previous is None or (distance,row['id']) < (previous['distance'],previous['id']):
                by_family[row['family']] = item
        return sorted(by_family.values(), key=lambda r:(r['distance'],r['family'],r['id']))[:self.neighbours]

    @staticmethod
    def _intervals(neighbours, guard=0., slack=0.):
        intervals = []
        for n in neighbours:
            row=n['row'];lo,hi=row.get('torso_interval',[row['torso_degrees']]*2)
            margin=row.get('sensitivity_degrees',0.)+guard+slack
            intervals.append([max(0.,lo-margin),min(89.999999,hi+margin)])
        return _union(intervals)

    def calibrate(self, rows):
        if self.calibration is not None:
            raise ValueError('One calibration pass only')
        if self.rows is None:
            raise ValueError('Fit first')
        rows=deepcopy(list(rows))
        for row in rows:self._validate(row,True)
        fit_families={r['family'] for r in self.rows}
        fit_sources={r['source_id'] for r in self.rows}
        if any(r['family'] in fit_families or r['source_id'] in fit_sources for r in rows):
            raise ValueError('Calibration must use disjoint families and sources')
        if len({r['family'] for r in rows}) < self.minimum_calibration_families:
            raise ValueError('Insufficient calibration families')
        distances={};residuals={};records=[]
        for row in rows:
            ns=self._neighbours(row,row['position'])
            if len(ns)!=3:raise ValueError('Three fit families required for every calibration context/class')
            key=(row['context'],row['position'],row['family'])
            distances.setdefault(key,[]).append(max(n['distance'] for n in ns))
            record=dict(id=row['id'],source_id=row['source_id'],family=row['family'],context=row['context'],position=row['position'],distance=distances[key][-1])
            if row['position']=='bottom':
                intervals=self._intervals(ns,row.get('sensitivity_degrees',0.))
                angle=row['torso_degrees'];residual=min(max(lo-angle,0.,angle-hi) for lo,hi in intervals)
                residuals.setdefault((row['context'],row['family']),[]).append(residual)
                record.update(residual_degrees=residual,reference_intervals=intervals)
            records.append(record)
        limits={}
        for (context,position,family),values in distances.items():
            limits.setdefault(context,{})[position]=max(limits.get(context,{}).get(position,0.),_quantile(values,.95))
        slack={}
        for (context,family),values in residuals.items():slack[context]=max(slack.get(context,0.),_quantile(values,.95))
        if not slack:raise ValueError('Bottom examples required for posture calibration')
        self.calibration=dict(class_distance_limits=limits,slack_degrees=slack,records=records,
                              meaning='Empirical max family95th percentile; not a probability guarantee')
        return self

    @staticmethod
    def _public(neighbours):
        return [{k:v for k,v in n.items() if k!='row'} for n in neighbours]

    def predict_position(self, query):
        ns=self._neighbours(query)
        result=dict(position=None, admitted=False, neighbours=self._public(ns))
        if self.calibration is None:return dict(result,reason='not_calibrated')
        if len(ns)!=3:return dict(result,reason='insufficient_compatible_families')
        votes={n['position'] for n in ns}
        if len(votes)!=1:return dict(result,reason='family_votes_disagree')
        position=ns[0]['position']
        limit=self.calibration['class_distance_limits'].get(query['context'],{}).get(position)
        if limit is None or max(n['distance'] for n in ns)>limit+1e-12:
            return dict(result,reason='outside_calibrated_class_distance')
        return dict(result,position=position,admitted=position!='neutral',reason='neutral_position' if position=='neutral' else 'three_family_agreement',distance_limit=limit)

    def assess_bottom(self, query):
        """Assess a supplied bottom pose independently of position recognition."""
        self._validate(dict(query,position='bottom'))
        ns=self._neighbours(query,'bottom')
        result=dict(outcome=None,message=None,neighbours=self._public(ns),measured_degrees=query['torso_degrees'])
        if self.calibration is None or query['context'] not in self.calibration['slack_degrees']:
            return dict(result,reason='not_calibrated')
        if len(ns)!=3:return dict(result,reason='insufficient_compatible_families')
        limit=self.calibration['class_distance_limits'].get(query['context'],{}).get('bottom')
        if limit is None or max(n['distance'] for n in ns)>limit+1e-12:
            return dict(result,reason='outside_calibrated_reference_context')
        slack=self.calibration['slack_degrees'][query['context']]
        intervals=self._intervals(ns,query.get('sensitivity_degrees',0.),slack)
        angle=query['torso_degrees'];inside=any(lo<=angle<=hi for lo,hi in intervals)
        result.update(accepted_intervals=intervals,slack_degrees=slack)
        if inside:return dict(result,outcome='affirmation',message='Good. Keep your chest lifted.',target_degrees=angle,reason='matches_compatible_reference_region')
        if angle>max(hi for lo,hi in intervals):
            return dict(result,outcome='adjustment',message='Lift your chest a little.',target_degrees=max(hi for lo,hi in intervals),reason='guide_toward_compatible_region',direction='less_forward_lean')
        return dict(result,reason='outside_supported_instruction_direction')

    def predict(self, query):
        position=self.predict_position(query)
        if position['position']!='bottom' or not position['admitted']:
            return dict(position=position,posture=None)
        return dict(position=position,posture=self.assess_bottom(query))

    def to_dict(self):
        return deepcopy(dict(schema_version=1,feature_names=self.feature_names,neighbours=self.neighbours,
                             minimum_fit_families=self.minimum_fit_families,minimum_calibration_families=self.minimum_calibration_families,
                             rows=self.rows,scaling=self.scaling,calibration=self.calibration))

    def save(self,path):
        if self.rows is None or self.calibration is None:
            raise ValueError('Only a fitted calibrated candidate can be saved')
        data=(json.dumps(self.to_dict(),sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
        with Path(path).open('xb') as f:f.write(data)
        return hashlib.sha256(data).hexdigest()

    @classmethod
    def load(cls,path,expected_sha256=None):
        data=Path(path).read_bytes()
        if expected_sha256 is not None and hashlib.sha256(data).hexdigest()!=expected_sha256:
            raise ValueError('Model hash mismatch')
        d=json.loads(data)
        if d.get('schema_version')!=1:raise ValueError('Unsupported model schema')
        result=cls(d['feature_names'],d['neighbours'],d['minimum_fit_families'],d['minimum_calibration_families'])
        for row in d['rows'] or []:result._validate(row,True)
        result.rows=d['rows'];result.scaling=d['scaling'];result.calibration=d['calibration']
        return result
