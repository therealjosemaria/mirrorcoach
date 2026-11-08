"""Performance adapter for an admitted hip-back lowering window.

MediaPipe Pose Full supplies landmarks upstream; ``hip_practice`` supplies the
unchanged projected displacement arithmetic. Neither detects the phase/context
passed here. This module does not fit a new hip range or prescribe a reverse cue.
"""

import math
from collections.abc import Mapping

from mirrorcoach.hip_practice import assess as assess_practice


SOURCE_IDS = ("t_QsjDtqHN4", "MdUaeVJGyR0", "AjS8ibRzTiU")
AFFIRMATION = "Good, hips back."
CORRECTION = "As you lower, move your hips back."


def _finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def assess(first, second, *, facing, phase, reference_id, evidence_id,
           context_compatible, minimum_bend=10.0, upper=None,
           reference_phase=None):
    """Return the shared component contract without scheduling speech.

    ``context_compatible`` is explicit caller admission of the same person, side
    view, leg, coordinates, exercise and comparable lowering window/anchor. It
    is not inferred by this adapter. ``first`` and ``second`` are chronological
    observations in that window, not a fixed setup target for every depth.

    The preserved criterion is strictly positive backward hip movement with at
    least ``minimum_bend`` knee bending. Zero is a sign boundary, not calibrated
    pose uncertainty. A finite ``upper`` is optional selected-reference metadata,
    requiring an explicit matching ``reference_phase`` and compatible window;
    no such upper was learned in the source review. Exceeding it reports a
    numeric departure only, never an invented move-forward instruction.

    Distances are pixels and comparable only within the admitted reference and
    coordinate context. Missing/unadmitted input returns unavailable, not praise.
    """
    result = dict(component="hips", relation="unavailable", value=None,
                  lower=0.0, upper=upper, distance=None,
                  reference_id=reference_id, evidence_id=evidence_id,
                  correction=None, affirmation=None, source_ids=list(SOURCE_IDS),
                  reason="unadmitted evidence", phase=phase,
                  context_supplied=True, reference_phase=reference_phase,
                  lower_inclusive=False, units="pixels")

    def unavailable(reason):
        result["reason"] = reason
        return result

    if not isinstance(reference_id, str) or not reference_id.strip():
        return unavailable("missing selected reference identity")
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        return unavailable("missing evidence identity")
    if context_compatible is not True:
        return unavailable("context/actor/view/leg/window compatibility not admitted")
    if phase not in ("initiation", "lowering"):
        return unavailable("caller-supplied phase is not an admitted lowering window")
    if facing not in ("image_left", "image_right"):
        return unavailable("unknown facing direction")
    if not _finite_number(minimum_bend) or minimum_bend <= 0:
        return unavailable("invalid minimum knee-bend evidence threshold")
    if upper is not None:
        if not _finite_number(upper) or upper <= 0:
            result["upper"] = None
            return unavailable("invalid selected reference upper bound")
        if reference_phase != phase:
            return unavailable("finite upper requires an explicit matching reference phase/window")
    elif reference_phase is not None and reference_phase != phase:
        return unavailable("selected reference phase differs from the observation window")
    for item in (first, second):
        if not isinstance(item, Mapping) or item.get("observable") is not True:
            return unavailable("missing or unobservable landmarks")
        for key in ("hip_relative_ankle_x_pixels", "knee_internal_degrees"):
            if not _finite_number(item.get(key)):
                return unavailable("missing/nonfinite hip or knee measurement")
    try:
        measured = assess_practice(first, second, exercise="bodyweight_squat",
                                   facing=facing, minimum_bend=minimum_bend)
    except ValueError:
        return unavailable("observations do not establish the required knee-bending window")
    value = measured["evidence"]["hip_back_change_pixels"]
    if not _finite_number(value) or not _finite_number(measured["evidence"]["knee_bend_change_degrees"]):
        return unavailable("nonfinite displacement after measurement arithmetic")
    result.update(value=value, evidence=measured["evidence"])
    if value <= 0:
        result.update(relation="below", distance=max(0.0, -value),
                      correction=CORRECTION,
                      reason="admitted lowering lacks positive projected hip-back movement")
    elif upper is not None and value > upper:
        result.update(relation="above", distance=value - upper,
                      reason="outside selected upper; reverse-direction coaching unsupported")
    else:
        result.update(relation="inside", distance=0.0, affirmation=AFFIRMATION,
                      reason="positive projected hip-back movement with admitted knee bending")
    return result
