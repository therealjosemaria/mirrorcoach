"""Qualitative toe-out criterion using estimated body-relative 3D foot vectors."""
import math

REQUIRED = (11,12,23,24,27,28,29,30,31,32)
AFFIRMATION = 'Good. Keep your toes slightly turned outward.'
ADJUSTMENT = 'Turn your toes slightly outward.'


def dot(a,b): return sum(x*y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mean(a,b): return tuple((x+y)/2 for x,y in zip(a,b))


def unit(v):
    length=math.sqrt(dot(v,v))
    if not math.isfinite(length) or length<=1e-8:
        raise ValueError('Degenerate body or foot axis')
    return tuple(x/length for x in v)


def planar(v,up):
    component=dot(v,up)
    return tuple(x-component*y for x,y in zip(v,up))


def assess(points,*,exercise,minimum_visibility=.6):
    if exercise!='bodyweight_squat' or points is None or len(points)!=33:
        raise ValueError('Selected squat and complete current world landmarks required')
    if not math.isfinite(minimum_visibility) or not 0<=minimum_visibility<=1:
        raise ValueError('Valid visibility threshold required')
    for i in REQUIRED:
        if len(points[i])!=4 or not all(math.isfinite(x) for x in points[i]) or points[i][3]<minimum_visibility:
            raise ValueError('Finite visible required landmarks needed')
    xyz=[tuple(p[:3]) for p in points]
    up=unit(sub(mean(xyz[11],xyz[12]),mean(xyz[27],xyz[28])))
    lateral=unit(planar(mean(sub(xyz[11],xyz[12]),sub(xyz[23],xyz[24])),up))
    left=unit(planar(sub(xyz[31],xyz[29]),up))
    right=unit(planar(sub(xyz[32],xyz[30]),up))
    components=(dot(left,lateral),-dot(right,lateral))
    following=all(x>0 for x in components)
    return dict(outcome='affirmation' if following else 'adjustment',
                message=AFFIRMATION if following else ADJUSTMENT,
                evidence=dict(model_left_outward_component=components[0],model_right_outward_component=components[1],
                              estimated_up=up,estimated_body_left=lateral,
                              model_left_foot_axis=left,model_right_foot_axis=right),
                assessed_practice='outward foot direction in estimated body-relative plane')
