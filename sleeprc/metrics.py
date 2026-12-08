"""Nightly metrics from a hypnogram or from stage probabilities.

Stage codes: 0 W, 1 N1, 2 N2, 3 N3, 4 REM; an epoch is 30 s.
TST total sleep time (min); SE sleep efficiency (% of the analysed window);
SOL sleep onset latency (min to the first sleep epoch); WASO wake after sleep
onset (min, first to last sleep epoch); REM and N3 as % of TST.
"""
import numpy as np

NAMES = ["TST", "SE", "SOL", "WASO", "REM", "N3"]
UNITS = dict(TST="min", SE="points", SOL="min", WASO="min", REM="points", N3="points")


def hard(stage):
    """Metrics of one hypnogram."""
    s = np.asarray(stage)
    sleep = s > 0
    tib, tst = len(s) / 2, sleep.sum() / 2
    idx = np.flatnonzero(sleep)
    if len(idx) == 0:
        return dict(TST=0.0, SE=0.0, SOL=tib, WASO=0.0, REM=np.nan, N3=np.nan)
    n = max(sleep.sum(), 1)
    return dict(TST=tst, SE=100 * tst / tib, SOL=idx[0] / 2,
                WASO=(s[idx[0]:idx[-1] + 1] == 0).sum() / 2,
                REM=100 * (s == 4).sum() / n, N3=100 * (s == 3).sum() / n)


def soft(P):
    """Expected metrics from probabilities (SOL and the WASO span use the most likely hypnogram)."""
    ps = 1 - P[:, 0]
    tib, tst = len(P) / 2, ps.sum() / 2
    idx = np.flatnonzero(P.argmax(1) > 0)
    a, b = (idx[0], idx[-1]) if len(idx) else (0, len(P) - 1)
    denom = max(ps.sum(), 1e-9)
    return dict(TST=tst, SE=100 * tst / tib, SOL=a / 2, WASO=P[a:b + 1, 0].sum() / 2,
                REM=100 * P[:, 4].sum() / denom, N3=100 * P[:, 3].sum() / denom)


def summaries(P):
    ent = -(P * np.log(P + 1e-12)).sum(1)
    return dict(conf=float(P.max(1).mean()), entropy=float(ent.mean()))


def change_estimate(P):
    """Per-night estimate used by the change rule (the one its thresholds were derived on)."""
    s, h = soft(P), hard(P.argmax(1))
    return {k: (h[k] if k == "SOL" else s[k]) for k in NAMES}
