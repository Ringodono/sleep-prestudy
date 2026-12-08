"""Evaluate the hard-night indicator (rules_v21.HARD_NIGHT_ENTROPY, 80th percentile of Sleep-EDF nights).

For each dataset: share of nights flagged; absolute error of the uncorrected v2 estimate (TST, SE,
REM, N3) on flagged vs other nights; on DOD-H also the experts' disagreement (mean per-epoch entropy of
the five scorers' labels, and the SD of TST between scorers). The threshold was set on Sleep-EDF only;
the DOD-H comparison is exploratory (DOD-H was used to discover the relation).
Run: .venv/bin/python src/hard_night.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.metrics import change_estimate, hard, summaries  # noqa: E402
from sleeprc.rules_v21 import HARD_NIGHT_ENTROPY as THR  # noqa: E402


def main():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    V = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes())
    ext = pickle.loads((ROOT / "data/external_nights.pkl").read_bytes())
    sets = {"sleepedf": [dict(P=(V[("cassette", n["subject"], n["night"])] + Y[("cassette", n["subject"], n["night"])]["P"]) / 2,
                              y=n["y"], scorers=None) for n in cas]}
    for ds in ("ucddb", "dod"):
        sets[ds] = [dict(P=n["P_v2"], y=n["y"], scorers=n["scorers"]) for n in ext if n["dataset"] == ds]
    lines = [f"Hard-night indicator: mean entropy > {THR} (80th percentile of Sleep-EDF nights)", "",
             "dataset   flagged     mean |error|, flagged vs other nights (uncorrected v2)"]
    for ds, N in sets.items():
        flag = np.array([summaries(n["P"])["entropy"] > THR for n in N])
        errs = {k: [] for k in ("TST", "SE", "REM", "N3")}
        for n in N:
            est, true = change_estimate(n["P"]), hard(n["y"][n["y"] >= 0])
            for k in errs:
                errs[k].append(abs(est[k] - true[k]))
        cells = []
        for k, e in errs.items():
            e = np.array(e)
            cells.append(f"{k} {e[flag].mean():.1f} vs {e[~flag].mean():.1f}" if flag.any() and (~flag).any() else f"{k} -")
        lines.append(f"{ds:9s} {flag.sum():3d}/{len(N):3d}    " + "; ".join(cells))
        if ds == "dod":
            ee, sd = [], []
            for n in N:
                S = n["scorers"]; ok = (S >= 0).all(0)
                Q = np.zeros((ok.sum(), 5))
                for s in S[:, ok]:
                    Q[np.arange(ok.sum()), s] += 1
                Q /= S.shape[0]
                ee.append(float((-(Q * np.log(Q + 1e-12)).sum(1)).mean()))
                sd.append(np.std([hard(s[s >= 0])["TST"] for s in S], ddof=1))
            ee, sd = np.array(ee), np.array(sd)
            lines += ["", "DOD-H, expert disagreement on flagged vs other nights:",
                      f"  mean expert entropy {ee[flag].mean():.3f} vs {ee[~flag].mean():.3f} "
                      f"(Mann-Whitney p = {mannwhitneyu(ee[flag], ee[~flag]).pvalue:.3f})",
                      f"  SD of TST between the five scorers {sd[flag].mean():.1f} vs {sd[~flag].mean():.1f} min "
                      f"(p = {mannwhitneyu(sd[flag], sd[~flag]).pvalue:.3f})"]
    (ROOT / "results/hard_night.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
