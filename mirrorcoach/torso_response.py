"""Response evidence for a selected torso-inclination reference.

Angles are forward-positive degrees from vertical, supplied by the caller's
existing landmark geometry. Context admission is supplied, not detected here.
This adapter neither fits references nor estimates spinal shape.
"""
import math
from numbers import Real

from .coaching_dictionary import CUES, choose


def _finite(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def assess(value, reference, *, evidence_id, view_context, position_context,
           observable=True, exercise="bodyweight_squat"):
    """Return shared component evidence without changing legacy policies.

    ``reference`` contains the existing id/exercise/view_context/position_context
    and minimum/target/maximum_degrees. A below-band angle is recorded but has
    no sourced reverse cue: a more upright accepted variation is not a defect.
    History, speech scheduling, and whether to act on a new observation belong
    to the session policy, not this stateless adapter.
    """
    lower = reference["minimum_degrees"]
    target = reference["target_degrees"]
    upper = reference["maximum_degrees"]
    if (not all(_finite(v) for v in (lower, target, upper))
            or not 0 <= lower <= target <= upper < 90):
        raise ValueError("Invalid selected torso reference band")
    for key in ("id", "exercise", "view_context", "position_context"):
        if not isinstance(reference.get(key), str) or not reference[key].strip():
            raise ValueError("Selected reference requires explicit identity and context")
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("An explicit evidence identity is required")
    if type(observable) is not bool:
        raise ValueError("observable must be a boolean evidence admission")

    result = dict(component="torso", relation="unavailable", value=None,
                  lower=lower, upper=upper, distance=None,
                  reference_id=reference["id"], evidence_id=evidence_id,
                  correction=None, affirmation=None, reason="unobservable",
                  source_ids=list(CUES[("torso", "needs_lift")].sources),
                  direction=None, cue_supported=False,
                  context_origin="caller_supplied", unit="degrees_from_vertical")
    if not observable:
        return result
    if (exercise != "bodyweight_squat" or reference["exercise"] != exercise
            or view_context != reference["view_context"]
            or position_context != reference["position_context"]):
        result["reason"] = "incompatible_context"
        return result
    if not _finite(value) or not 0 <= value < 90:
        result["reason"] = "invalid_inclination_measurement"
        return result
    result["value"] = float(value)
    if value < lower:
        result.update(relation="below", distance=lower-value,
                      reason="below_selected_band_no_sourced_reverse_cue")
    elif value > upper:
        result.update(relation="above", distance=value-upper,
                      correction=choose("torso", "needs_lift"),
                      direction="less_forward_lean", cue_supported=True,
                      reason="above_selected_compatible_reference")
    else:
        result.update(relation="inside", distance=0.0,
                      affirmation=choose("torso", "matches"), cue_supported=True,
                      reason="matches_selected_compatible_reference")
    return result


def assess_regions(value, reference, **context):
    """Adapt already selected compatible fitted-reference intervals verbatim.

    Reference selection remains the existing bank's responsibility. Disjoint
    regions stay disjoint; a nearest-boundary tie supplies no directional cue.
    History must account for changed regions before claiming physical progress.
    """
    regions = reference.get("accepted_intervals")
    if not isinstance(regions, (list, tuple)) or not regions:
        raise ValueError("Explicit compatible accepted intervals are required")
    for region in regions:
        if (not isinstance(region, (list, tuple)) or len(region) != 2
                or not all(_finite(v) for v in region)
                or not 0 <= region[0] <= region[1] < 90):
            raise ValueError("Invalid compatible torso interval")
    # Invalid observations still traverse assess's admission guards.
    ranked = []
    for index, (lower, upper) in enumerate(regions):
        distance = max(lower-value, value-upper, 0) if _finite(value) else 0
        ranked.append((distance, index, lower, upper))
    ranked.sort()
    distance, index, lower, upper = ranked[0]
    criterion = dict(reference, minimum_degrees=lower,
                     target_degrees=(lower+upper)/2, maximum_degrees=upper)
    result = assess(value, criterion, **context)
    result["accepted_intervals"] = [list(r) for r in regions]
    result["selected_interval"] = index
    result["reference_selection"] = "caller_supplied_compatible_bank_regions"
    if (result["relation"] in ("above", "below") and len(ranked) > 1
            and math.isclose(distance, ranked[1][0], abs_tol=1e-12)):
        result.update(correction=None, direction=None, cue_supported=False,
                      reason="equidistant_regions_no_unique_direction")
    return result
