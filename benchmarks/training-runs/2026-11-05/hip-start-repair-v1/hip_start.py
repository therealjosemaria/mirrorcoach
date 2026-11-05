"""Experimental hip-back initiation feedback, not a whole-descent form grade."""
from copy import deepcopy

from mirrorcoach.hip_practice import assess

AFFIRMATION = "Good. You started the squat by moving your hips back."


class HipStartGuidance:
    """One caller-declared person/view/squat bout; create anew after any change.

    Call only on independently admitted lowering samples, in capture order.
    An observation retained here describes the start, never current whole form.
    """

    def __init__(self, setup, *, facing):
        self.setup = deepcopy(setup)
        self.facing = facing
        self.observation = None

    def update(self, measurement):
        if self.observation is not None:
            return None
        result = assess(self.setup, measurement, exercise="bodyweight_squat",
                        facing=self.facing, minimum_bend=10)
        result = deepcopy(result)
        result["assessed_practice"] = "hip-back initiation at first admitted bending sample"
        if result["outcome"] == "affirmation":
            result["message"] = AFFIRMATION
        self.observation = deepcopy(result)
        return result
