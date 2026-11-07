"""Causal, scoped knee-bend sequence; no form judgement or model inference."""
import math


def knee_angle(points,size,chain):
    if points is None or len(points)!=33 or len(size)!=2:raise ValueError('Missing pose')
    if any(points[i][3]<.8 for i in chain):raise ValueError('Low landmark visibility')
    a,b,c=[(points[i][0]*size[0],points[i][1]*size[1]) for i in chain]
    v=(a[0]-b[0],a[1]-b[1]);w=(c[0]-b[0],c[1]-b[1]);den=math.hypot(*v)*math.hypot(*w)
    if den<100:raise ValueError('Leg segments too small')
    return math.degrees(math.acos(max(-1.,min(1.,(v[0]*w[0]+v[1]*w[1])/den))))


class Movement:
    def __init__(self):
        self.baseline=None;self.state='setup';self.minimum=None;self.count=0;self.last=None

    def observe(self,t,angle):
        if not math.isfinite(t) or not math.isfinite(angle):raise ValueError('Finite observation required')
        if self.last is not None and not 0<t-self.last<=.25:raise ValueError('Ordered continuous samples required')
        self.last=t
        if self.baseline is None:self.baseline=angle;return None
        if self.state=='setup':
            self.count=self.count+1 if angle<=self.baseline-8 else 0
            if self.count>=2:self.state='lowering';self.minimum=angle;self.count=0;return 'lowering'
        elif self.state=='lowering':
            self.minimum=min(self.minimum,angle)
            self.count=self.count+1 if self.baseline-self.minimum>=20 and angle>=self.minimum+2 else 0
            if self.count>=2:self.state='rising';self.count=0;return 'rising'
        elif self.state=='rising':
            self.count=self.count+1 if angle>=self.baseline-10 else 0
            if self.count>=2:self.state='complete';return 'standing'
        return None
