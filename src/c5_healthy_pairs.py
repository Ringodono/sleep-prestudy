"""Supplementary C5 analysis: individual change detection on the healthy two-night pairs.

The frozen C5 test uses the 22 temazepam/placebo pairs, which contain too few meaningful
changes (TST 3, SE 1) to judge. Here each of the 75 people with two nights is held out
in turn: the change threshold (1.96 x SD of model-minus-expert change) and the
within-person SD are computed from the other 74 people only, then the held-out person's
night-2-minus-night-1 change is classified. Meaningful = |expert change| > within-person SD.
Caught = reported with the expert's sign; false = reported but not a meaningful change of
that sign. Reported as a supplement; it does not replace the frozen C5.
Run: .venv/bin/python src/c5_healthy_pairs.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from stager_trial import night_rows, wilson  # noqa: E402

NAMES = ["TST", "SE", "SOL", "WASO", "REM", "N3"]


def pairs(R):
    two = R.groupby("subject").filter(lambda d: len(d) == 2).sort_values(["subject", "night"])
    g = two.groupby("subject")
    D = pd.DataFrame({"subject": list(g.groups)})
    for k in NAMES:
        D[f"de_{k}"] = g[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0]).to_numpy()
        D[f"dm_{k}"] = g[f"change_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0]).to_numpy()
    return D


def evaluate(name, D):
    lines = [f"## {name}: {len(D)} people, leave-one-person-out",
             "metric  meaningful  caught (rate, 95% CI)        false reports (of non-meaningful)   C5 rule (>=5, >=50%, false <= 10% of pairs)"]
    res = {}
    for k in NAMES:
        de, dm = D[f"de_{k}"].to_numpy(), D[f"dm_{k}"].to_numpy()
        mean_ful = np.zeros(len(D), bool); rep = np.zeros(len(D), bool)
        for i in range(len(D)):
            o = np.arange(len(D)) != i
            wsd = de[o].std(ddof=1) / np.sqrt(2)
            thr = 1.96 * (dm[o] - de[o]).std(ddof=1)
            mean_ful[i], rep[i] = abs(de[i]) > wsd, abs(dm[i]) > thr
        same = np.sign(dm) == np.sign(de)
        caught = int((rep & mean_ful & same).sum()); false = int((rep & ~(mean_ful & same)).sum())
        nm = int(mean_ful.sum())
        lo, hi = wilson(caught, nm) if nm else (np.nan, np.nan)
        ok = nm >= 5 and caught / max(nm, 1) >= 0.5 and false <= 0.1 * len(D)
        res[k] = dict(meaningful=nm, caught=caught, false=false, ok=ok)
        lines.append(f"{k:6s}  {nm:5d}       {caught:3d} ({caught / max(nm, 1):4.0%}, [{lo:.0%}, {hi:.0%}])"
                     f"          {false:3d} of {len(D) - nm}                          {'pass' if ok else 'fail'}")
    return res, lines


def main():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    vp = ROOT / "data/v2_probs.pkl"
    N = pickle.loads(vp.read_bytes()) if vp.exists() else None
    for n in cas:
        key = ("cassette", n["subject"], n["night"])
        n["team"], n["yasa"] = n["P"], Y[key]["P"]
        n["avg"] = (n["team"] + n["yasa"]) / 2
        if N:
            n["norm"] = N[key]
            n["norm_yasa"] = (n["norm"] + n["yasa"]) / 2
    cands = [("team", "team v1"), ("yasa", "YASA"), ("avg", "avg(team, YASA)")]
    if N:
        cands += [("norm", "team + night normalisation"), ("norm_yasa", "avg(normalised team, YASA)")]
    text = ["Supplementary C5: individual change on healthy two-night pairs (does not replace the frozen C5)",
            "False-report limit scaled from the frozen 2 of 22 pairs to 10% of pairs.", ""]
    for key, name in cands:
        _, lines = evaluate(name, pairs(night_rows(cas, key)))
        text += lines + [""]
    (ROOT / "results/c5_healthy_pairs.txt").write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    main()
