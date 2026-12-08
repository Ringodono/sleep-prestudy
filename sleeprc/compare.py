"""Two-night comparison under the change rule and the C5 gate.

If a metric has not passed C5, the individual change is not shown at all (as in the
proposal's worked example); the view shows the pilot-cohort reference result instead.
"""
from .metrics import NAMES
from .rules import CHANGE_THRESHOLD, COHORT_REFERENCE, INDIVIDUAL_CHANGE_VALIDATED


def compare(change_a, change_b):
    """change_a/b: per-night change estimates (metrics.change_estimate); returns night B minus night A."""
    out = {}
    for k in NAMES:
        if INDIVIDUAL_CHANGE_VALIDATED[k]:
            diff, thr = change_b[k] - change_a[k], CHANGE_THRESHOLD[k]
            out[k] = dict(validated=True, change=round(diff, 1), threshold=thr, reported=abs(diff) > thr)
        else:
            m, lo, hi = COHORT_REFERENCE[k]
            out[k] = dict(validated=False, cohort_reference=dict(mean=m, ci95=[lo, hi]))
    return out
