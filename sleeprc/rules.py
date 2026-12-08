"""Frozen rules, 2 December 2026 (proposal Section 3; repository tag rules-2026-12-02).

Every number the trust layer uses is here and nowhere else. Do not edit these
values: a change would break the freeze that the confirmatory tests rely on.
Source of each value: the 153-night pilot (results/reliability.txt,
results/labels.txt, results/change_counts.txt), as stated in the proposal.
"""
RULES_VERSION = "rules-2026-12-02"
COVERAGE = 0.90

# 90% range half-width around the corrected estimate, one width per metric (proposal 2.2)
HALF_WIDTH = dict(TST=48, SE=8.7, SOL=17, WASO=53, REM=8.1, N3=7.6)

# within-person night-to-night SD of the expert value: SD(night 2 - night 1) / sqrt(2), 75 people
WITHIN_SD = dict(TST=53.4, SE=9.9, SOL=22.4, WASO=93.9, REM=6.0, N3=4.8)

# mean expert value over the 153 nights; a metric is eligible for a label only if WITHIN_SD < MEAN
MEAN = dict(TST=415.9, SE=77.4, SOL=17.7, WASO=93.2, REM=20.1, N3=10.2)

# change rule: a two-night change is reported only above 1.96 x SD of (model change - expert change)
CHANGE_THRESHOLD = dict(TST=70, SE=11)

# C5: individual change interpretation is offered only for metrics that passed C5
# (>= 5 meaningful changes, >= 50% caught, <= 2 false reports in 22 pairs).
# Pilot: TST 3 meaningful, SE 1 -> not validated. The Week 11 nested run may set
# TST/SE to True; WASO, SOL, REM and N3 stay False by the frozen rule.
INDIVIDUAL_CHANGE_VALIDATED = dict(TST=False, SE=False, SOL=False, WASO=False, REM=False, N3=False)

# reference result shown instead: 22-participant pilot cohort (temazepam minus placebo, tool), mean [95% CI]
COHORT_REFERENCE = dict(
    TST=(22.8, 6.6, 39.0), SE=(4.9, 1.8, 7.9), SOL=(-0.7, -4.6, 3.3),
    WASO=(-26.6, -42.4, -10.7), REM=(-0.8, -2.0, 0.3), N3=(-1.5, -3.4, 0.5))
COHORT_REFERENCE_SOURCE = ("Sleep-EDF telemetry pilot cohort, 22 participants, temazepam minus placebo, "
                           "tool estimate, mean and 95% CI")

# analysis window when the user gives no lights-on time: end 30 min after the last sleep epoch
TRAILING_WAKE_EPOCHS = 60
