"""Site calibration (frozen 8 December 2026, before the DOD-H scoring; tag site-cal-2026-12-08).

A new laboratory provides k nights scored by its own experts. For each metric:
  offset      d = mean(estimate - expert) over the k calibration nights
  estimate    corrected estimate = estimate - d
  half-width  hw_site = hw_ref * sqrt(1 + 1/k)   (the offset is itself estimated from k nights)
  label       the frozen label rule, applied with hw_site
Default k = 5. Nothing else changes (stager, correction, change rule). Rationale: the UCDDB run
showed a site-specific constant offset (TST +20 to +26 min) with error spread below the
within-person SD, i.e. a shift, not noise.
"""
import json

import numpy as np

from .metrics import NAMES

K_DEFAULT = 5
# exploratory, 9 Dec 2026 (results/v3_calibration_k.txt): in a noisy group (DOD-O) the k-night offset is off by
# ~11 min at k = 5 and ~5 min at k = 20; reports calibrated with fewer nights carry a warning
K_RECOMMENDED = 15


def from_table(rows):
    """rows: iterable of dicts with night, metric, estimate, expert (one row per night and metric)."""
    est, tru = {}, {}
    for r in rows:
        est.setdefault(r["night"], {})[r["metric"]] = float(r["estimate"])
        tru.setdefault(r["night"], {})[r["metric"]] = float(r["expert"])
    nights = [n for n in est if all(m in est[n] and m in tru[n] for m in NAMES)]
    if not nights:
        raise ValueError(f"no night has all metrics {NAMES}")
    return fit([est[n] for n in nights], [tru[n] for n in nights])


def save(site, path):
    with open(path, "w") as f:
        json.dump(site, f, indent=2)


def load(path):
    with open(path) as f:
        s = json.load(f)
    if not isinstance(s.get("k"), int) or s["k"] < 1 or set(s.get("offset", {})) != set(NAMES):
        raise ValueError(f"{path}: not a site calibration file (needs k and an offset for {NAMES})")
    return s


def fit(estimates, truths):
    """estimates, truths: lists of {metric: value} for the k calibration nights."""
    k = len(estimates)
    return dict(k=k, offset={m: float(np.mean([e[m] - t[m] for e, t in zip(estimates, truths)])) for m in NAMES})


def half_width(hw_ref, k):
    return hw_ref * np.sqrt(1 + 1 / k)


def apply(estimate, site, rules):
    """Return {metric: (corrected value, lo, hi, half-width, label)}."""
    out = {}
    for m in NAMES:
        v = estimate[m] - site["offset"][m]
        hw = half_width(rules.HALF_WIDTH[m], site["k"])
        sd = rules.WITHIN_SD[m]
        lab = "not_eligible" if sd >= rules.MEAN[m] else ("reliable" if hw <= sd else "caution")
        lo, hi = v - hw, v + hw
        if m in ("SE", "REM", "N3"):
            lo, hi = max(lo, 0), min(hi, 100)
        out[m] = (v, max(lo, 0), hi, hw, lab)
    return out
