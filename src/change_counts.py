"""C5 pass/fail counts: caught, missed and false change reports per metric, and group-level
95% confidence intervals for the temazepam-minus-placebo change (expert and model).
Meaningful expert change: |expert change| > within-person night-to-night SD (healthy two-night data).
Reported change: |model change| > 1.96 x SD of (model - expert) change in healthy two-night data."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
R = pd.read_csv(ROOT / "data/reliability_edf.csv")
T = pd.read_csv(ROOT / "data/telemetry_metrics.csv")
pv = T.pivot(index="subject", columns="drug")
NAMES = ["TST", "SE", "SOL", "WASO", "REM", "N3"]
est_col = {k: (f"soft_{k}" if k in ("TST", "SE", "REM", "N3", "WASO") else f"argmax_{k}") for k in NAMES}
two = R.groupby("subject").filter(lambda d: len(d) == 2)
g = two.groupby("subject")
out = ["metric  meaningful(>)  report(>)  meaningful  caught  missed  false  | group mean change, 95% CI: expert / model"]
for k in NAMES:
    d_true = g[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0])
    d_est = g[est_col[k]].agg(lambda v: v.iloc[1] - v.iloc[0])
    wsd = d_true.std(ddof=1) / np.sqrt(2)
    thr = 1.96 * (d_est - d_true).std(ddof=1)
    de = pv[(f"expert_{k}", "temazepam")] - pv[(f"expert_{k}", "placebo")]
    dm = pv[(f"transfer_{k}", "temazepam")] - pv[(f"transfer_{k}", "placebo")]
    mean_ful = np.abs(de) > wsd
    rep = np.abs(dm) > thr
    caught = int((rep & mean_ful & (np.sign(dm) == np.sign(de))).sum())
    missed = int((mean_ful & ~(rep & (np.sign(dm) == np.sign(de)))).sum())
    false = int((rep & ~(mean_ful & (np.sign(dm) == np.sign(de)))).sum())
    def ci(x):
        m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x)); h = stats.t.ppf(0.975, len(x) - 1) * se
        return f"{m:+.1f} [{m-h:+.1f}, {m+h:+.1f}]"
    out.append(f"{k:6s}  {wsd:8.1f}       {thr:6.1f}     {int(mean_ful.sum()):3d}       {caught:3d}     {missed:3d}    {false:3d}   | {ci(de)} / {ci(dm)}")
(ROOT / "results/change_counts.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
