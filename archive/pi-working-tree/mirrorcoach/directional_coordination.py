"""Research geometry only; no anatomical diagnosis or cue authorization.

Monocular estimated coordinates/visibility do not establish a positional error
bound. A bend-plane proxy is not knee travel or patella orientation.
"""
import math
import numpy as np


def _v(value):
    a = np.asarray(value, dtype=float)
    if a.shape != (3,) or not np.isfinite(a).all():
        raise ValueError("Finite 3-vector required")
    return a


def _budget(value):
    if value is None:
        return None
    if isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise ValueError("Nonnegative finite positional upper bound required")
    return float(value)


def orientation_error_bound(length, radius):
    """Worst angular perturbation for an endpoint vector inside a radius ball."""
    if not math.isfinite(length) or not math.isfinite(radius) or radius < 0:
        raise ValueError("Finite nonnegative radius required")
    if length <= radius or length <= 0:
        return None
    return math.degrees(math.asin(min(1., radius / length)))


def bend_plane_proxy(hip, knee, ankle, heel, toe, *, positional_error_upper=None):
    """Unsigned foot angle outside estimated hip-knee-ankle plane [0,90] deg.

    Error certificate is conditional on caller's actual Euclidean coordinate
    upper bound, not visibility. No distinction between inward/outward mechanics.
    """
    hip,knee,ankle,heel,toe = map(_v,(hip,knee,ankle,heel,toe))
    eps = _budget(positional_error_upper)
    a,b,f = hip-knee,ankle-knee,toe-heel
    n = np.cross(a,b)
    la,lb,lf,ln = map(float,map(np.linalg.norm,(a,b,f,n)))
    if min(la,lb,lf,ln) <= 1e-12:
        return {"status":"degenerate_geometry","angle_degrees":None,
                "error_bound_degrees":None,"interval_degrees":[0.,90.]}
    angle = math.degrees(math.asin(min(1., abs(float(n @ f))/(ln*lf))))
    bound = None
    if eps is not None:
        # Each difference vector error <=2eps. Cross-product expansion:
        # da x b + a x db + da x db.
        normal_radius = 2*eps*(la+lb) + 4*eps*eps
        en,ef = orientation_error_bound(ln,normal_radius),orientation_error_bound(lf,2*eps)
        if en is not None and ef is not None:
            bound = min(90.,en+ef)
    return {"status":"conditional_bound" if bound is not None else "uncertified_proxy",
            "angle_degrees":angle,"bend_plane_sine":ln/(la*lb),
            "foot_length":lf,"error_bound_degrees":bound,
            "interval_degrees":[max(0.,angle-bound),min(90.,angle+bound)] if bound is not None else [0.,90.]}


def support_plane_coordination(knee, ankle, start_knee, start_ankle, heel, toe,
                               *, support_normal=None, registered_frame=False,
                               positional_error_upper=None):
    """Signed foot-relative knee displacement vs foot axis on support plane.

    Not an anatomical joint rotation or safety verdict. Normal must be independent
    calibration; camera vertical is not silently substituted. Static-foot support,
    task context, persistence and validated action mapping remain separate gates.
    """
    k,a,k0,a0,h,t = map(_v,(knee,ankle,start_knee,start_ankle,heel,toe))
    eps = _budget(positional_error_upper)
    if support_normal is None or not registered_frame:
        return {"status":"missing_support_plane_or_registered_frame",
                "signed_degrees":None,"error_bound_degrees":None}
    g = _v(support_normal)
    if np.linalg.norm(g) <= 1e-12:
        raise ValueError("Nonzero support normal required")
    g = g/np.linalg.norm(g)
    project = lambda v: v - g*float(g @ v)
    travel,foot = project((k-a)-(k0-a0)),project(t-h)
    lt,lf = float(np.linalg.norm(travel)),float(np.linalg.norm(foot))
    if min(lt,lf) <= 1e-12:
        return {"status":"degenerate_projected_motion","signed_degrees":None,
                "error_bound_degrees":None}
    angle = math.degrees(math.atan2(float(g @ np.cross(foot,travel)),float(foot @ travel)))
    bound = None
    if eps is not None:
        et,ef = orientation_error_bound(lt,4*eps),orientation_error_bound(lf,2*eps)
        if et is not None and ef is not None:
            bound=min(180.,et+ef)
    return {"status":"conditional_bound" if bound is not None else "uncertified_motion",
            "signed_degrees":angle,"error_bound_degrees":bound,
            "projected_travel_length":lt,"projected_foot_length":lf}


def frame_support(world, image, ids, *, visibility=.6):
    w,i=np.asarray(world),np.asarray(image)
    if w.shape != (33,4) or i.shape != (33,4):
        raise ValueError("Matching 33x4 frame arrays required")
    a,b=w[ids],i[ids]
    return bool(np.isfinite(a).all() and np.isfinite(b).all()
                and ((a[:,3]>=visibility)&(a[:,3]<=1)).all()
                and ((b[:,3]>=visibility)&(b[:,3]<=1)).all()
                and ((b[:,:2]>=0)&(b[:,:2]<=1)).all())


def rigid_segment_error_lower_bound(lengths):
    """Necessary coordinate error >= length range/4 under fixed rigid length.

    This is NEVER an upper accuracy guarantee. Use only observed past frames.
    """
    values=np.asarray(lengths,dtype=float)
    if values.ndim!=1 or len(values)<2 or not np.isfinite(values).all() or (values<0).any():
        raise ValueError("At least two finite nonnegative lengths required")
    return float(np.ptp(values)/4)


def projected_axis_length(image, heel, toe, *, width, height):
    if not (isinstance(width,int) and isinstance(height,int) and width>0 and height>0):
        raise ValueError("Positive integer source dimensions required")
    xy=np.asarray(image,dtype=float)[[heel,toe],:2]
    if not np.isfinite(xy).all():
        raise ValueError("Finite image coordinates required")
    return float(np.linalg.norm((xy[1]-xy[0])*[width,height]))
