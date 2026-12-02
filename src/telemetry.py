"""Layer 3: can single-channel EEG (+ EOG) see what a sleeping pill does?

Sleep-EDF telemetry study: 22 people with mild difficulty falling asleep, one
night on temazepam and one on placebo, scored by experts. Two models:
  transfer     trained on the 20 healthy cassette subjects only, as a device
               trained elsewhere would be
  in-domain    leave-one-person-out on the telemetry nights themselves
For each metric: the temazepam-minus-placebo effect from the expert hypnogram
and from the model, a paired test for each, and how well the per-person
effects agree.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, ttest_rel

from common import RAW, RES, add_context, cross_predict, read_edf, read_hypnogram, spectral_features
from nights import _cached, cassette
from quality import metrics, start_time
from reliability import soft
from sleepedf import CODE

ST = RAW / "sleep-edfx"
NAMES = ["TST", "SE", "SOL", "WASO", "REM", "N3"]


def sheet():
    d = pd.read_excel(ST / "ST-subjects.xls", engine="xlrd", header=None, skiprows=2)
    d.columns = ["subject", "age", "sex", "placebo_night", "placebo_off", "tema_night", "tema_off"]
    return d.dropna(subset=["subject"]).astype({"subject": int, "placebo_night": int, "tema_night": int})


def st_night(psg):
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    sig, _ = read_edf(psg, want={"EEG Fpz-Cz", "EOG horizontal"})
    x, fs = sig["EEG Fpz-Cz"]
    n = int(len(x) / fs // 30)
    y = np.full(n, -1)
    for onset, duration, label in read_hypnogram(hyp):
        a = int(onset // 30)
        y[a:a + int(duration // 30)] = CODE.get(label, -1)
    F = []
    for ch in ("EEG Fpz-Cz", "EOG horizontal"):
        s, f = sig[ch]
        step = int(round(30 * f))
        F.append(add_context(np.asarray([spectral_features(s[e * step:(e + 1) * step], f) for e in range(n)],
                                        np.float32)))
    subj, night = int(psg.name[3:5]), int(psg.name[5])
    row = sheet().set_index("subject").loc[subj]
    drug = "temazepam" if row.tema_night == night else "placebo"
    off = row.tema_off if drug == "temazepam" else row.placebo_off
    st = start_time(psg)
    off_dt = datetime.combine(st.date(), off)
    if off_dt < st - timedelta(hours=6):
        off_dt += timedelta(days=1)
    a = max(int((off_dt - st).total_seconds() // 30), 0)
    last = np.where(y > 0)[0][-1]
    b = min(last + 61, n)
    return dict(subject=subj, night=night, drug=drug, X=np.hstack(F)[a:b], y=y[a:b])


def telemetry_nights():
    def build():
        from concurrent.futures import ProcessPoolExecutor
        files = sorted((ST / "sleep-telemetry").glob("*-PSG.edf"))
        with ProcessPoolExecutor(3) as pool:
            return list(pool.map(st_night, files))
    return _cached("telemetry", build)


def fill_unscored(P, y):
    bad = y < 0
    if bad.any() and (~bad).any():
        idx = np.flatnonzero(~bad)
        for i in np.flatnonzero(bad):
            P[i] = P[idx[np.argmin(np.abs(idx - i))]]
    return P


def main():
    source = cassette()
    tele = telemetry_nights()
    Xs = np.vstack([n["X"][n["y"] >= 0] for n in source])
    ys = np.concatenate([n["y"][n["y"] >= 0] for n in source])
    model = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=0,
                               deterministic=True, force_col_wise=True, verbose=-1).fit(Xs, ys)
    # in-domain: leave-one-person-out on the telemetry nights
    lab = [n["y"] >= 0 for n in tele]
    Xt = np.vstack([n["X"][m] for n, m in zip(tele, lab)])
    yt = np.concatenate([n["y"][m] for n, m in zip(tele, lab)])
    gt = np.concatenate([[n["subject"]] * m.sum() for n, m in zip(tele, lab)])
    Pin = cross_predict(Xt, yt, gt, folds=len(set(gt)))
    start, rows = 0, []
    for n, m in zip(tele, lab):
        Ptr = model.predict_proba(n["X"])
        Pi = np.full((len(n["y"]), 5), np.nan)
        Pi[m] = Pin[start:start + m.sum()]
        start += m.sum()
        Pi = fill_unscored(Pi, n["y"])
        true = metrics(n["y"][n["y"] >= 0])
        row = dict(subject=n["subject"], drug=n["drug"],
                   acc_transfer=(Ptr.argmax(1)[m] == n["y"][m]).mean(),
                   acc_indomain=(Pi.argmax(1)[m] == n["y"][m]).mean())
        for k in NAMES:
            row[f"expert_{k}"] = true[k]
        for tag, P in (("transfer", Ptr), ("indomain", Pi)):
            am, sf = metrics(P.argmax(1)), soft(P, 4)
            for k in NAMES:
                row[f"{tag}_{k}"] = sf[k] if k in ("TST", "SE", "REM", "N3", "WASO") else am[k]
        rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(RES.parent / "data" / "telemetry_metrics.csv", index=False)
    pair = R.pivot(index="subject", columns="drug")
    out = [f"Sleep-EDF telemetry: {R.subject.nunique()} people x (temazepam, placebo)",
           f"epoch accuracy: transfer from healthy cassette subjects {R.acc_transfer.mean():.3f}, "
           f"in-domain leave-one-person-out {R.acc_indomain.mean():.3f}", "",
           "effect = temazepam minus placebo, mean over people (paired t-test p); r = agreement of "
           "per-person effects with the expert's",
           f"{'metric':7s}{'expert':>18s}{'transfer model':>26s}{'in-domain model':>26s}"]
    for k in NAMES:
        cells = []
        eff_e = pair[(f"expert_{k}", "temazepam")] - pair[(f"expert_{k}", "placebo")]
        cells.append(f"{eff_e.mean():+6.1f} (p={ttest_rel(pair[(f'expert_{k}', 'temazepam')], pair[(f'expert_{k}', 'placebo')]).pvalue:.3f})")
        for tag in ("transfer", "indomain"):
            a, b = pair[(f"{tag}_{k}", "temazepam")], pair[(f"{tag}_{k}", "placebo")]
            eff = a - b
            r = pearsonr(eff, eff_e)[0]
            cells.append(f"{eff.mean():+6.1f} (p={ttest_rel(a, b).pvalue:.3f}) r={r:+.2f}")
        out.append(f"{k:7s}" + "".join(f"{c:>26s}" for c in cells))
    out += ["", "single-night agreement in this population: SD of error (bias)",
            f"{'metric':7s}{'transfer':>18s}{'in-domain':>18s}"]
    for k in NAMES:
        c = []
        for tag in ("transfer", "indomain"):
            e = R[f"{tag}_{k}"] - R[f"expert_{k}"]
            c.append(f"{e.std(ddof=1):6.1f} ({e.mean():+5.1f})")
        out.append(f"{k:7s}" + "".join(f"{x:>18s}" for x in c))
    (RES / "telemetry.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
