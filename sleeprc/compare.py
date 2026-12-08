"""Two-night comparison under the change rule and the C5 gate.

If a metric has not passed C5, the individual change is not shown at all (as in the
proposal's worked example); the view shows the pilot-cohort reference result instead.
"""
from .metrics import NAMES
from . import rules as v1


def compare(change_a, change_b, r=v1):
    """change_a/b: per-night change estimates (metrics.change_estimate); returns night B minus night A."""
    out = {}
    for k in NAMES:
        if r.INDIVIDUAL_CHANGE_VALIDATED[k]:
            diff, thr = change_b[k] - change_a[k], r.CHANGE_THRESHOLD[k]
            out[k] = dict(validated=True, change=round(diff, 1), threshold=thr, reported=abs(diff) > thr)
        else:
            m, lo, hi = r.COHORT_REFERENCE[k]
            out[k] = dict(validated=False, cohort_reference=dict(mean=m, ci95=[lo, hi]))
    return out
