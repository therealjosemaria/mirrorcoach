"""Measured image-plane features; no posture labels, recognition or coaching."""
import math
from itertools import product

FEATURE_NAMES = ['knee_internal_degrees', 'hip_knee_vertical_per_leg',
                 'hip_ankle_backward_per_leg', 'projected_femur_shank_ratio']


def select_static_side(points,size,*,facing):
    """First usable visible leg; a static reference needs no standing predecessor."""
    errors=[]
    for side in ('left','right'):
        try:
            extract(points,size,facing=facing,side=side)
            return side
        except ValueError as error:errors.append(str(error))
    raise ValueError('No usable static leg/torso: '+'; '.join(errors))


def extract(points, size, *, facing, side='left'):
    if facing not in ('image_left', 'image_right') or side not in ('left', 'right'):
        raise ValueError('Explicit facing and frozen leg required')
    if points is None or len(points)!=33 or len(size)!=2 or min(size)<=0:
        raise ValueError('Full pose and image dimensions required')
    chain=(23,25,27,29,31) if side=='left' else (24,26,28,30,32)
    required=set(chain)|{11,12,23,24}
    for i in required:
        p=points[i]
        if len(p)!=4 or not all(math.isfinite(v) for v in p):
            raise ValueError('Nonfinite required point')
        if p[3]<.8 or not all(2<=p[j]*size[j]<=size[j]-2 for j in (0,1)):
            raise ValueError('Required point not visible within2px margin')
    xy=lambda i:(points[i][0]*size[0],points[i][1]*size[1])
    hip,knee,ankle=[xy(i) for i in chain[:3]]
    femur,shank=math.dist(hip,knee),math.dist(knee,ankle)
    if min(femur,shank)<10:
        raise ValueError('Leg segment below10pixels')
    a=(hip[0]-knee[0],hip[1]-knee[1]);b=(ankle[0]-knee[0],ankle[1]-knee[1])
    internal=math.degrees(math.acos(max(-1.,min(1.,sum(x*y for x,y in zip(a,b))/(femur*shank)))))
    shoulder=tuple(sum(xy(i)[j] for i in (11,12))/2 for j in (0,1))
    pelvis=tuple(sum(xy(i)[j] for i in (23,24))/2 for j in (0,1))
    if math.dist(shoulder,pelvis)<10:
        raise ValueError('Torso segment below10pixels')
    sign=-1 if facing=='image_left' else 1
    def angle(s,h):return math.degrees(math.atan2(sign*(s[0]-h[0]),h[1]-s[1]))
    theta=angle(shoulder,pelvis)
    sensitivity=max(abs(angle((shoulder[0]+a,shoulder[1]+b),(pelvis[0]+c,pelvis[1]+d))-theta)
                    for a,b,c,d in product((-1,1),repeat=4))
    return dict(features=[internal,(hip[1]-knee[1])/(femur+shank),
                          -sign*(hip[0]-ankle[0])/(femur+shank),femur/shank],
                torso_degrees=theta,sensitivity_degrees=sensitivity,
                selected_side=side,minimum_visibility=min(points[i][3] for i in required),
                measurement_scope='Projected image-plane geometry; +/-1pixel sensitivity,not calibrated anatomical error')
