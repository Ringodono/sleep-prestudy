"""Unit tests for the nightly metrics (sleeprc/metrics.py) on small hand-made hypnograms.

Every expected value is worked out by hand in the comments, from the definitions in metrics.py:
one epoch = 30 s = 0.5 min; stages 0 W, 1 N1, 2 N2, 3 N3, 4 REM; sleep = any stage other than W.
  TST  = sleep epochs / 2                          (min)
  SE   = 100 * TST / TIB, TIB = all epochs / 2     (% of the analysed window)
  SOL  = index of the first sleep epoch / 2        (min)
  WASO = W epochs from the first to the last sleep epoch / 2   (min; wake after the last sleep is not WASO)
  REM, N3 = 100 * epochs of that stage / sleep epochs          (% of TST)
No data needed.
"""
import math

import numpy as np
import pytest

from sleeprc.metrics import NAMES, hard, soft

W, N1, N2, N3, REM = 0, 1, 2, 3, 4


def check(got, expected):
    assert set(got) == set(NAMES)
    for name, value in expected.items():
        if isinstance(value, float) and math.isnan(value):
            assert math.isnan(got[name]), name
        else:
            assert got[name] == pytest.approx(value), name


def test_typical_night():
    #        index:  0  1  2  3   4   5   6  7  8   9   10  11   12   13 14 15
    stages = [W, W, W, N1, N2, N2, W, W, N2, N3, N3, REM, REM, W, W, W]
    # 16 epochs -> TIB 8 min. Sleep epochs: 3, 4, 5, 8, 9, 10, 11, 12 = 8 -> TST 4 min, SE 100 * 4 / 8 = 50.
    # First sleep at index 3 -> SOL 1.5 min. Between index 3 and 12 the W epochs are 6, 7 -> WASO 1 min
    # (13-15 come after the last sleep epoch and do not count). REM 2 / 8 = 25 %, N3 2 / 8 = 25 %.
    check(hard(stages), dict(TST=4.0, SE=50.0, SOL=1.5, WASO=1.0, REM=25.0, N3=25.0))


def test_no_sleep():
    # 10 W epochs: TIB 5 min, no sleep -> TST 0, SE 0, SOL = whole window (5 min), WASO 0,
    # REM and N3 undefined (no sleep to take a percentage of).
    check(hard([W] * 10), dict(TST=0.0, SE=0.0, SOL=5.0, WASO=0.0, REM=float("nan"), N3=float("nan")))


def test_all_sleep():
    # 10 N2 epochs: TST 5 = TIB 5 -> SE 100; sleep from epoch 0 -> SOL 0; no wake -> WASO 0; REM 0 %, N3 0 %.
    check(hard([N2] * 10), dict(TST=5.0, SE=100.0, SOL=0.0, WASO=0.0, REM=0.0, N3=0.0))


def test_single_sleep_epoch():
    # 6 epochs (TIB 3 min), only index 3 is REM: TST 0.5, SE 100 * 0.5 / 3 = 16.67, SOL 1.5,
    # WASO 0 (first = last sleep epoch), REM 1 / 1 = 100 %, N3 0 %.
    check(hard([W, W, W, REM, W, W]), dict(TST=0.5, SE=100 * 0.5 / 3, SOL=1.5, WASO=0.0, REM=100.0, N3=0.0))


def test_wake_after_last_sleep_is_not_waso():
    # Sleep, then only wake to the end: the trailing wake lowers SE but is not WASO.
    # 8 epochs (TIB 4), sleep 0-2 (TST 1.5) -> SE 37.5, WASO 0.
    check(hard([N2, N2, N3, W, W, W, W, W]), dict(TST=1.5, SE=37.5, SOL=0.0, WASO=0.0, N3=100 / 3))


def test_soft_equals_hard_for_certain_probabilities():
    # A one-hot probability matrix is a hypnogram with no uncertainty: both versions must agree.
    stages = [W, W, W, N1, N2, N2, W, W, N2, N3, N3, REM, REM, W, W, W]
    check(soft(np.eye(5)[stages]), hard(stages))


def test_soft_with_uncertain_epoch():
    P = np.array([
        [1.0, 0, 0.0, 0, 0],   # W
        [0.0, 0, 1.0, 0, 0],   # N2
        [0.4, 0, 0.6, 0, 0],   # unsure: 60 % N2
        [0.0, 0, 0.0, 0, 1],   # REM
    ])
    # Expected sleep = 0 + 1 + 0.6 + 1 = 2.6 epochs -> TST 1.3 min; TIB 2 min -> SE 65.
    # Most likely stages W, N2, N2, REM: first sleep at index 1 -> SOL 0.5; span 1-3 holds
    # 0 + 0.4 + 0 = 0.4 expected W epochs -> WASO 0.2. REM 100 * 1 / 2.6 = 38.46 %, N3 0 %.
    check(soft(P), dict(TST=1.3, SE=65.0, SOL=0.5, WASO=0.2, REM=100 / 2.6, N3=0.0))
