"""Label rule (C4): eligible if within-person SD < mean; reliable if half-width <= within-person SD."""
from . import rules as v1

RELIABLE, CAUTION, NOT_ELIGIBLE = "reliable", "caution", "not_eligible"


def label(metric, r=v1):
    hw, sd = r.HALF_WIDTH[metric], r.WITHIN_SD[metric]
    if sd >= r.MEAN[metric]:
        return NOT_ELIGIBLE
    return RELIABLE if hw <= sd else CAUTION
