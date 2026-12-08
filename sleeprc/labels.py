"""Label rule (C4): eligible if within-person SD < mean; reliable if half-width <= within-person SD."""
from .rules import HALF_WIDTH, MEAN, WITHIN_SD

RELIABLE, CAUTION, NOT_ELIGIBLE = "reliable", "caution", "not_eligible"


def label(metric):
    hw, sd = HALF_WIDTH[metric], WITHIN_SD[metric]
    if sd >= MEAN[metric]:
        return NOT_ELIGIBLE
    return RELIABLE if hw <= sd else CAUTION
