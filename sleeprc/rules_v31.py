"""Rules v3.1, 13 December 2026 (tag rules-v3.1-2026-12-13): v3 with the group reference re-derived for v3.

Only COHORT_REFERENCE (and its source text) differs from v3. v3 carried the v2 values over without re-deriving them
(rules_v3.py imports them from rules_v2); results/v3_telemetry.txt re-derived them with the v3 tool. Every number
used by the tests (half-widths, labels, thresholds, window model, stager, hard-night threshold) is v3's, imported
unchanged, so the independent tests of v3 (DOD-O, HMC) apply to v3.1 as they are.
"""
from .rules_v3 import (CHANGE_THRESHOLD, CORRECTION, COVERAGE, HALF_WIDTH, HARD_NIGHT_ENTROPY,  # noqa: F401
                       INDIVIDUAL_CHANGE_VALIDATED, MEAN, STAGER, TRAILING_WAKE_EPOCHS, WINDOW_MODEL, WITHIN_SD)

RULES_VERSION = "rules-v3.1-2026-12-13"

# 22-participant Sleep-EDF telemetry cohort, temazepam minus placebo, v3 tool estimate: mean and 95% CI
# (results/v3_telemetry.txt, line "Re-derived for v3")
COHORT_REFERENCE = {'TST': (22.0, 6.3, 37.6), 'SE': (4.5, 1.7, 7.4), 'SOL': (-1.0, -6.0, 4.1),
                    'WASO': (-22.7, -36.9, -8.5), 'REM': (-0.4, -1.9, 1.1), 'N3': (-2.0, -3.8, -0.1)}
COHORT_REFERENCE_SOURCE = ("Sleep-EDF telemetry pilot cohort, 22 participants, temazepam minus placebo, "
                           "v3 tool estimate, mean and 95% CI")
