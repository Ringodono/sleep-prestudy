"""Layers 1 and 2 of the sleep project.

Layer 1, metric-aware estimation: nightly metrics from the stage probabilities
  argmax       metrics of the most likely hypnogram (the usual way)
  soft         expected values from the probabilities (TST, SE, REM %, N3 %, WASO)
  threshold    wake threshold tuned per metric on the other people
  recalibrated ridge regression from night-level summaries, fitted on the other people
Layer 2, per-night intervals for the recalibrated estimate
  constant     +/- quantile of the other people's absolute errors
  adaptive     scaled by the night's uncertainty (mean entropy of the probabilities)
plus an "unreliable night" flag for the 20% widest intervals.
Everything is leave-one-person-out on top of out-of-fold probabilities.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge

from common import RES
from nights import cassette, watch
from quality import metrics

THRESHOLDS = np.round(np.arange(0.15, 0.86, 0.05), 2)


def hyp_from(P, t=None):
    if t is None:
        return P.argmax(1)
    return np.where(P[:, 0] >= t, 0, 1 + P[:, 1:].argmax(1))


def soft(P, rem):
    ps = 1 - P[:, 0]
    tib = len(P) / 2
    tst = ps.sum() / 2
    hard = P.argmax(1) > 0
    idx = np.flatnonzero(hard)
    a, b = (idx[0], idx[-1]) if len(idx) else (0, len(P) - 1)
    out = dict(TST=tst, SE=100 * tst / tib, SOL=a / 2, WASO=P[a:b + 1, 0].sum() / 2,
               REM=100 * P[:, rem].sum() / max(ps.sum(), 1e-9))
    if P.shape[1] == 5:
        out["N3"] = 100 * P[:, 3].sum() / max(ps.sum(), 1e-9)
    return out


def summaries(P):
    ent = -(P * np.log(P + 1e-12)).sum(1)
    return dict(conf=P.max(1).mean(), entropy=ent.mean())


def evaluate(nights, names, rem, n3):
    rows = []
    for n in nights:
        y = n["y"]
        true = metrics(y[y >= 0], n3=n3, rem=rem)
        row = dict(subject=n["subject"], **{f"true_{k}": true[k] for k in names})
        am = metrics(hyp_from(n["P"]), n3=n3, rem=rem)
        sf = soft(n["P"], rem)
        for k in names:
            row[f"argmax_{k}"], row[f"soft_{k}"] = am[k], sf[k]
        for t in THRESHOLDS:
            mt = metrics(hyp_from(n["P"], t), n3=n3, rem=rem)
            for k in names:
                row[f"t{t}_{k}"] = mt[k]
        row.update(summaries(n["P"]))
        rows.append(row)
    R = pd.DataFrame(rows)
    subj = R.subject.to_numpy()
    for k in names:
        thr, rec = np.zeros(len(R)), np.zeros(len(R))
        for s in np.unique(subj):
            o, i = subj != s, subj == s
            err = {t: np.abs(R.loc[o, f"t{t}_{k}"] - R.loc[o, f"true_{k}"]).mean() for t in THRESHOLDS}
            best = min(err, key=err.get)
            thr[i] = R.loc[i, f"t{best}_{k}"]
            F = R[[f"argmax_{k}", f"soft_{k}", "conf", "entropy"]].to_numpy()
            model = Ridge(alpha=1.0).fit((F[o] - F[o].mean(0)) / (F[o].std(0) + 1e-9), R.loc[o, f"true_{k}"])
            rec[i] = model.predict((F[i] - F[o].mean(0)) / (F[o].std(0) + 1e-9))
        R[f"threshold_{k}"], R[f"recalibrated_{k}"] = thr, rec
    return R


def layer1(R, names, units, title):
    out = [title, "SD of error (lower is better); bias in brackets",
           f"{'metric':8s}{'argmax':>16s}{'soft':>16s}{'threshold':>16s}{'recalibrated':>16s}"]
    for k in names:
        cells = []
        for m in ("argmax", "soft", "threshold", "recalibrated"):
            e = R[f"{m}_{k}"] - R[f"true_{k}"]
            cells.append(f"{e.std(ddof=1):6.1f} ({e.mean():+5.1f})")
        out.append(f"{k:8s}" + "".join(f"{c:>16s}" for c in cells) + f"  {units[k]}")
    return out


def layer2(R, names, units):
    subj = R.subject.to_numpy()
    out = ["", "per-night intervals around the recalibrated estimate (leave-one-person-out)",
           f"{'metric':8s}{'target':>7s}{'constant: cover, width':>26s}{'adaptive: cover, width':>26s}"
           f"{'width~error rho':>17s}{'abs error flagged / rest':>27s}"]
    for k in names:
        err = (R[f"recalibrated_{k}"] - R[f"true_{k}"]).to_numpy()
        a = np.abs(err)
        unc = R.entropy.to_numpy()
        for target in (0.8, 0.9):
            wc, wa = np.zeros(len(R)), np.zeros(len(R))
            for s in np.unique(subj):
                o, i = subj != s, subj == s
                level = min(np.ceil(target * (o.sum() + 1)) / o.sum(), 1)
                wc[i] = np.quantile(a[o], level)
                # error scale grows with the night's uncertainty; floored at half the median error
                slope, icpt = np.polyfit(unc[o], a[o], 1)
                floor = 0.5 * np.median(a[o]) + 1e-9
                sig_o = np.maximum(icpt + slope * unc[o], floor)
                sig_i = np.maximum(icpt + slope * unc[i], floor)
                wa[i] = np.quantile(a[o] / sig_o, level) * sig_i
            rho = spearmanr(wa, a)[0]
            flag = wa >= np.quantile(wa, 0.8)
            out.append(f"{k:8s}{target:>7.0%}{np.mean(a <= wc):>12.0%}, +/-{wc.mean():6.1f}{'':6s}"
                       f"{np.mean(a <= wa):>8.0%}, +/-{wa.mean():6.1f}{'':6s}{rho:>+9.2f}"
                       f"{a[flag].mean():>14.1f} / {a[~flag].mean():.1f} {units[k]}")
    return out


def main():
    out = []
    specs = [
        ("Sleep-EDF, EEG Fpz-Cz + EOG", cassette(), ["TST", "SE", "SOL", "WASO", "REM", "N3"], 4, True),
        ("Apple Watch, motion + heart rate", watch(), ["TST", "SE", "SOL", "WASO", "REM"], 2, False),
    ]
    units = dict(TST="min", SE="%", SOL="min", WASO="min", REM="%TST", N3="%TST")
    for title, nights, names, rem, n3 in specs:
        R = evaluate(nights, names, rem, n3)
        R.to_csv(RES.parent / "data" / f"reliability_{'edf' if n3 else 'watch'}.csv", index=False)
        out += layer1(R, names, units, f"## {title}: {len(R)} nights, {R.subject.nunique()} people")
        out += layer2(R, names, units) + [""]
        print("\n".join(out[-(len(names) * 3 + 8):]), flush=True)
    (RES / "reliability.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
