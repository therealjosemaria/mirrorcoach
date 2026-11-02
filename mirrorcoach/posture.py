"""Accepted-only posture reference distances; not calibrated correctness scores."""
import math

from .reference import KEYS,WEIGHTS,valid_feature_row


def positive_definite(matrix):
    if len(matrix)!=4 or any(len(row)!=4 for row in matrix):raise ValueError('4x4 precision required')
    if any(not math.isfinite(v) for row in matrix for v in row):raise ValueError('Finite precision required')
    if any(abs(matrix[i][j]-matrix[j][i])>1e-6 for i in range(4) for j in range(4)):
        raise ValueError('Symmetric precision required')
    lower=[[0.]*4 for _ in range(4)]
    for i in range(4):
        for j in range(i+1):
            value=matrix[i][j]-sum(lower[i][k]*lower[j][k] for k in range(j))
            if i==j:
                if value<=0:raise ValueError('Positive-definite precision required')
                lower[i][j]=math.sqrt(value)
            else:lower[i][j]=value/lower[j][j]


class PostureReference:
    def __init__(self,model):
        if model['feature_keys']!=list(KEYS):raise ValueError('Posture feature order mismatch')
        self.banks=model['banks'];self.swap=model.get('allow_left_right_swap',True)
        if not self.banks:raise ValueError('No accepted reference banks')
        for bank in self.banks:
            if len(bank['mean'])!=4 or any(not math.isfinite(v) for v in bank['mean']):raise ValueError('Finite four-angle mean required')
            positive_definite(bank['precision'])

    def score(self,row,phase):
        values=[row.get(k) for k in KEYS]
        if not valid_feature_row(row):
            return {'status':'insufficient_visibility_or_features','distance':None}
        banks=[bank for bank in self.banks if bank['phase']==phase]
        if not banks:return {'status':'phase_unknown_or_unsupported','distance':None}
        candidates=[('direct',values)]
        if self.swap:candidates.append(('left_right_swapped',[values[1],values[0],values[3],values[2]]))
        best=None
        for orientation,query in candidates:
            for bank in banks:
                residual=[a-b for a,b in zip(query,bank['mean'])]
                scaled=[x*math.sqrt(w) for x,w in zip(residual,WEIGHTS)]
                squared=sum(scaled[i]*bank['precision'][i][j]*scaled[j] for i in range(4) for j in range(4))/sum(WEIGHTS)
                distance=math.sqrt(max(0.,squared))
                if best is None or distance<best['distance']:
                    best={'status':'reference_distance_only','distance':distance,'reference_seconds':bank['reference_seconds'],
                          'comparison_orientation':orientation,'reference_coordinate_residual_degrees':dict(zip(KEYS,residual)),
                          'limits':'Distance is not correctness, safety or a fault probability. Swapped coordinates do not identify the physical side for a correction.'}
                    if 'source_id' in bank:best['reference_source_id']=bank['source_id']
        return best
