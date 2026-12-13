"""Proportional bias of v3 (Bland and Altman, 1999) and coverage of the frozen 90% ranges, from results/per_night_v3.csv.

For each dataset and metric (TST, SE):
  bias slope   = OLS slope of error (tool - expert) on the mean of tool and expert
  spread slope = OLS slope of |residual of that fit| on the same mean
  coverage     = share of nights with |error| <= frozen v3 half-width, Wilson 95% CI
Sleep-EDF has two nights per person, so its standard errors are clustered by person (normal approximation) and its
coverage CI is a person-level bootstrap (10,000 resamples of the 78 people, seed 0) instead of Wilson.
HMC (one night per person) comes from results/hmc/score_nights_v3.csv, scored once under its approved plan.
Reproduces the IE section's table (Sleep_Report_Card_Industrial_Engineering_FINAL.pdf, pages 7 and 12).

  .venv\\Scripts\\python.exe scripts\\proportional_bias.py   ->  results/proportional_bias_v3.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"sleepedf": "Sleep-EDF", "ucddb": "UCDDB", "dod": "DOD-H", "dodo": "DOD-O"}


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def slope(x, y, groups=None):
    """OLS slope with 95% CI; cluster-robust (normal approximation) when groups are given. Returns slope, lo, hi, resid."""
    X = np.column_stack([np.ones_like(x), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    n = len(y)
    xtx_inv = np.linalg.inv(X.T @ X)
    if groups is None:
        v = xtx_inv * (e @ e / (n - 2))
        q = stats.t.ppf(0.975, n - 2)
    else:
        meat = sum(np.outer(X[groups == g].T @ e[groups == g], X[groups == g].T @ e[groups == g])
                   for g in np.unique(groups))
        g_n = len(np.unique(groups))
        v = g_n / (g_n - 1) * (n - 1) / (n - 2) * xtx_inv @ meat @ xtx_inv
        q = stats.norm.ppf(0.975)
    se = np.sqrt(v[1, 1])
    return b[1], b[1] - q * se, b[1] + q * se, e


def cluster_ci(inside, groups, n_boot=10000, seed=0):
    """95% percentile CI of a proportion, resampling whole people."""
    df = pd.DataFrame({"g": groups, "x": inside}).groupby("g").x.agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(df), (n_boot, len(df)))
    share = df[idx, 0].sum(axis=1) / df[idx, 1].sum(axis=1)
    return np.percentile(share, 2.5), np.percentile(share, 97.5)


def verdict(lo, hi):
    return "no clear trend" if lo <= 0 <= hi else "proportional"


def main():
    d = pd.read_csv(ROOT / "results/per_night_v3.csv")
    d = d[(d.variant == "v3") & d.metric.isin(["TST", "SE"])]
    lines = ["Proportional bias and coverage of v3 (results/per_night_v3.csv; scripts/proportional_bias.py)",
             "slope < 0: the tool overestimates low values and underestimates high values.",
             "",
             f"{'dataset':10s} {'metric':6s} {'n':>4s}  {'bias slope [95% CI]':28s} {'spread slope [95% CI]':28s} "
             f"{'coverage [95% CI]':18s} verdict"]
    for ds in ["sleepedf", "ucddb", "dod", "dodo"]:
        for m in ["TST", "SE"]:
            g = d[(d.dataset == ds) & (d.metric == m)]
            x = ((g.expert + g.estimate) / 2).to_numpy()
            y = g.error.to_numpy()
            groups = pd.factorize(g.person)[0] if ds == "sleepedf" else None
            b, lo, hi, e = slope(x, y, groups)
            sb, slo, shi, _ = slope(x, np.abs(e), groups)
            k, n = int((g.error.abs() <= g.half_width).sum()), len(g)
            clo, chi = wilson(k, n) if groups is None else cluster_ci(
                (g.error.abs() <= g.half_width).to_numpy(int), groups)
            lines.append(f"{NAMES[ds]:10s} {m:6s} {n:4d}  {b:+.3f} [{lo:+.3f}, {hi:+.3f}]       "
                         f"{sb:+.3f} [{slo:+.3f}, {shi:+.3f}]       {k / n:4.0%} [{clo:.0%}, {chi:.0%}]    "
                         f"{verdict(lo, hi)}")
    H = pd.read_csv(ROOT / "results/hmc/score_nights_v3.csv")
    H = H[~H.excluded.astype(bool)]
    for m in ["TST", "SE"]:
        est, exp = H[f"est_{m}"].to_numpy(float), H[f"true_{m}"].to_numpy(float)
        x, y = (est + exp) / 2, est - exp
        b, lo, hi, e = slope(x, y)
        sb, slo, shi, _ = slope(x, np.abs(e))
        inside = H[f"cov_{m}"].astype(str).str.lower().eq("true").to_numpy()
        k, n = int(inside.sum()), len(H)
        clo, chi = wilson(k, n)
        lines.append(f"{'HMC':10s} {m:6s} {n:4d}  {b:+.3f} [{lo:+.3f}, {hi:+.3f}]       "
                     f"{sb:+.3f} [{slo:+.3f}, {shi:+.3f}]       {k / n:4.0%} [{clo:.0%}, {chi:.0%}]    "
                     f"{verdict(lo, hi)}")
    out = ROOT / "results/proportional_bias_v3.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
