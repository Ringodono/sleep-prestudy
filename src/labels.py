"""Proposal revision: label rule per metric, coverage table, and paired-change agreement.

Label rule: a metric is labelled "reliable" on a night when the half-width of its 90%
interval is no larger than the metric's tolerance, defined as the same person's
night-to-night SD in the reference (within-person SD) computed from the training
people only. Intervals: uncertainty-scaled (entropy) intervals as in reliability.py,
leave-one-person-out. Change rule: a two-night difference is reported as a change
only if |difference| > 1.96 * sqrt(2) * (single-night error SD from Sleep-EDF validation).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from scipy.stats import ttest_rel

ROOT = Path(__file__).resolve().parent.parent
R = pd.read_csv(ROOT / "data/reliability_edf.csv")
NAMES = ["TST", "SE", "SOL", "WASO", "REM", "N3"]
UNIT = dict(TST="min", SE="points", SOL="min", WASO="min", REM="points", N3="points")
subj = R.subject.to_numpy()

# night-to-night within-person SD per metric, from people with two nights
def within_sd(df, k):
    two = df.groupby("subject").filter(lambda d: len(d) == 2)
    d = two.groupby("subject")[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0])
    return d.std(ddof=1) / np.sqrt(2)

N = len(R)
out = [f"Coverage and label rule, EEG + EOG, {N} nights / {R.subject.nunique()} people, leave-one-person-out",
       "metric  covered(90%)  mean half-width  tolerance  labelled reliable  |err|<=tol: reliable / caution   MAE reliable / caution"]
rows = []
for k in NAMES:
    est = R[f"recalibrated_{k}"].to_numpy(); err = np.abs(est - R[f"true_{k}"].to_numpy()); unc = R.entropy.to_numpy()
    hw, tol = np.zeros(len(R)), np.zeros(len(R))
    for s in np.unique(subj):
        o, i = subj != s, subj == s
        level = min(np.ceil(0.9 * (o.sum() + 1)) / o.sum(), 1)
        slope, icpt = np.polyfit(unc[o], err[o], 1)
        floor = 0.5 * np.median(err[o]) + 1e-9
        so, si = np.maximum(icpt + slope * unc[o], floor), np.maximum(icpt + slope * unc[i], floor)
        hw[i] = np.quantile(err[o] / so, level) * si
        tol[i] = within_sd(R[o], k)
    cov = err <= hw
    rel = hw <= tol
    a = (err[rel] <= tol[rel]).mean() if rel.any() else np.nan
    b = (err[~rel] <= tol[~rel]).mean() if (~rel).any() else np.nan
    out.append(f"{k:6s}  {cov.sum():3d}/{N} ({cov.mean():.0%})   {hw.mean():6.1f} {UNIT[k]:6s}  {tol.mean():6.1f}     {rel.sum():3d}/{N}            "
               f"{a:.0%} / {b:.0%}                       {err[rel].mean() if rel.any() else float('nan'):5.1f} / {err[~rel].mean() if (~rel).any() else float('nan'):5.1f}")
    rows.append(dict(metric=k, covered=int(cov.sum()), half_width=hw.mean(), tol=tol.mean(), n_rel=int(rel.sum()),
                     within_rel=a, within_cau=b))

# paired change agreement, temazepam vs placebo, transfer model
T = pd.read_csv(ROOT / "data/telemetry_metrics.csv")
SDERR = {k: (R[f"soft_{k}"] - R[f"true_{k}"]).std(ddof=1) if k in ("TST", "SE", "REM", "N3", "WASO")
         else (R[f"argmax_{k}"] - R[f"true_{k}"]).std(ddof=1) for k in NAMES}
pv = T.pivot(index="subject", columns="drug")
out += ["", "Two-night change, temazepam minus placebo, 22 people, model trained on healthy people only",
        "metric  expert mean (p)   model mean (p)   change-agreement bias  95% LoA          threshold  flagged  wrong sign  expert says no group effect"]
for k in NAMES:
    de = pv[(f"expert_{k}", "temazepam")] - pv[(f"expert_{k}", "placebo")]
    dm = pv[(f"transfer_{k}", "temazepam")] - pv[(f"transfer_{k}", "placebo")]
    diff = dm - de
    bias, sd = diff.mean(), diff.std(ddof=1)
    thr = 1.96 * np.sqrt(2) * SDERR[k]
    flag = np.abs(dm) > thr
    wrong = (flag & (np.sign(dm) != np.sign(de))).sum()
    pe = ttest_rel(pv[(f"expert_{k}", "temazepam")], pv[(f"expert_{k}", "placebo")]).pvalue
    pm = ttest_rel(pv[(f"transfer_{k}", "temazepam")], pv[(f"transfer_{k}", "placebo")]).pvalue
    out.append(f"{k:6s}  {de.mean():+6.1f} ({pe:.3f})   {dm.mean():+6.1f} ({pm:.3f})   {bias:+6.1f} {UNIT[k]:6s}  [{bias-1.96*sd:+6.1f}, {bias+1.96*sd:+6.1f}]  {thr:6.1f}   {flag.sum():2d}/22    {wrong}")

# example person for the end-to-end walk-through
ex = []
for s in pv.index:
    de = pv.loc[s, ("expert_TST", "temazepam")] - pv.loc[s, ("expert_TST", "placebo")]
    dm = pv.loc[s, ("transfer_TST", "temazepam")] - pv.loc[s, ("transfer_TST", "placebo")]
    ex.append((s, de, dm, pv.loc[s, ("transfer_REM", "temazepam")] - pv.loc[s, ("transfer_REM", "placebo")],
               pv.loc[s, ("expert_REM", "temazepam")] - pv.loc[s, ("expert_REM", "placebo")],
               pv.loc[s, ("transfer_TST", "placebo")], pv.loc[s, ("expert_TST", "placebo")]))
E = pd.DataFrame(ex, columns=["subj", "dTST_exp", "dTST_mod", "dREM_mod", "dREM_exp", "TST_plac_mod", "TST_plac_exp"])
out += ["", "candidates for the worked example (TST and REM changes):", E.round(1).to_string(index=False),
        "", "error SD used for change thresholds: " + ", ".join(f"{k} {v:.1f}" for k, v in SDERR.items())]
(ROOT / "results/labels.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))

# ---- change threshold from the error of CHANGES (healthy people with two nights), applied to the drug nights
est_col = {k: (f"soft_{k}" if k in ("TST", "SE", "REM", "N3", "WASO") else f"argmax_{k}") for k in NAMES}
two = R.groupby("subject").filter(lambda d: len(d) == 2).sort_values(["subject"])
CH = {}
for k in NAMES:
    g = two.groupby("subject")
    d_est = g[est_col[k]].agg(lambda v: v.iloc[1] - v.iloc[0])
    d_true = g[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0])
    CH[k] = (d_est - d_true).std(ddof=1)
out2 = ["", f"Change threshold from healthy people's two nights ({two.subject.nunique()} people): 1.96 x SD of (model change - expert change)",
        "metric  change-error SD  threshold  drug nights flagged  wrong sign  expert change also beyond threshold"]
for k in NAMES:
    de = pv[(f"expert_{k}", "temazepam")] - pv[(f"expert_{k}", "placebo")]
    dm = pv[(f"transfer_{k}", "temazepam")] - pv[(f"transfer_{k}", "placebo")]
    thr = 1.96 * CH[k]
    flag = np.abs(dm) > thr
    wrong = int((flag & (np.sign(dm) != np.sign(de))).sum())
    agree = int((flag & (np.abs(de) > thr) & (np.sign(dm) == np.sign(de))).sum())
    out2.append(f"{k:6s}  {CH[k]:6.1f}          {thr:6.1f}     {int(flag.sum()):2d}/22               {wrong}           {agree}/{int(flag.sum())}")
(ROOT / "results/labels.txt").write_text((ROOT / "results/labels.txt").read_text() + "\n".join(out2) + "\n")
print("\n".join(out2))
