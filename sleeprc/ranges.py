"""Population-calibrated 90% ranges: estimate +/- the frozen half-width of the metric."""
from . import rules as v1

BOUNDS = dict(SE=(0, 100), REM=(0, 100), N3=(0, 100))


def interval(metric, value, r=v1):
    hw = r.HALF_WIDTH[metric]
    lo, hi = value - hw, value + hw
    floor, ceil = BOUNDS.get(metric, (0, None))
    lo = max(lo, floor)
    if ceil is not None:
        hi = min(hi, ceil)
    return lo, hi, hw
