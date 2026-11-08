"""Selected-target stance assessment; placement evidence is supplied, not detected.

MediaPipe Pose Full supplies landmarks upstream. ``relative_width`` is the
current ankle/shoulder span ratio divided by that of the compatible reference.
The historical comparator is unchanged. The default band preserves its +/-10%.
"""

import math
from numbers import Real


SOURCE_IDS = ("t_QsjDtqHN4", "9jzO-mRvLok", "MdUaeVJGyR0", "AjS8ibRzTiU")


def _finite(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def assess(relative_width, *, reference_id, evidence_id, lower=0.9, upper=1.1,
           observable=True, comparable_view=True, placement_confirmed=False,
           source_ids=SOURCE_IDS):
    """Assess an explicitly confirmed setup/reposition against a selected target.

    Callers must establish compatible reference/view and actual placement from
    visible evidence. Do not set ``placement_confirmed`` from ratio changes or
    missing landmarks. Session policy retains established stance during a set;
    this stateless adapter cannot detect continuity or repositioning itself.
    """
    if not (_finite(lower) and _finite(upper) and 0 < lower <= 1 <= upper
            and lower < upper):
        raise ValueError("stance band must be finite, positive, ordered and contain 1")
    if not all(isinstance(x, str) and x.strip() for x in (reference_id, evidence_id)):
        raise ValueError("reference_id and evidence_id must identify supplied evidence")
    sources = list(source_ids)
    if not sources or not all(isinstance(x, str) and x.strip() for x in sources):
        raise ValueError("source_ids must identify the stance instruction sources")
    valid = _finite(relative_width) and relative_width > 0
    result = dict(component="stance", relation="unavailable",
                  value=float(relative_width) if valid else None,
                  lower=float(lower), upper=float(upper), distance=None,
                  reference_id=reference_id, evidence_id=evidence_id,
                  correction=None, affirmation=None, reason="invalid_width",
                  source_ids=sources)
    for admitted, reason in ((observable is True, "unobservable"),
                             (comparable_view is True, "incomparable_view"),
                             (placement_confirmed is True, "placement_not_confirmed"),
                             (valid, "invalid_width")):
        if not admitted:
            result["reason"] = reason
            return result
    if relative_width < lower:
        result.update(relation="below", distance=float(lower-relative_width),
                      correction="Move your feet a little farther apart.",
                      reason="narrower_than_selected_target")
    elif relative_width > upper:
        result.update(relation="above", distance=float(relative_width-upper),
                      correction="Bring your feet a little closer together.",
                      reason="wider_than_selected_target")
    else:
        result.update(relation="inside", distance=0.0, affirmation="Good stance.",
                      reason="matches_selected_target")
    return result
