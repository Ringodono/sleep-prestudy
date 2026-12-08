"""Week 10 stager trial: team model vs YASA under the frozen rules (proposal Section 3).

Both stagers go through the same trust layer (sleeprc), leave-one-person-out:
for each held-out person, the correction, the 90% half-widths and the within-person
SDs are fitted on the other people only; the stager never saw the held-out person
(team model: out-of-fold probabilities from person-wise 10-fold CV; YASA: pre-trained
on other datasets, applied zero-shot).
Drug stress test (C5): team model trained on all cassette nights (the default stager),
YASA zero-shot; change thresholds by the frozen method (1.96 x SD of model-minus-expert
change in the healthy two-night pairs) computed for each stager.
Selection rule (frozen): YASA becomes the default stager if its ranges meet C3 and its
TST and SE meet C1 at least as well as the team model.
An average of the two stagers' probabilities is reported as exploratory only: it is not
one of the frozen options.
Run: .venv/bin/python src/stager_trial.py   (after src/yasa_probs.py)
"""
import pickle
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import Ridge
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.metrics import NAMES, UNITS, change_estimate, hard, soft, summaries  # noqa: E402
from sleeprc import rules  # noqa: E402

C1 = dict(TST=10, SE=2)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def night_rows(nights, key):
    rows = []
    for n in nights:
        P, y = n[key], n["y"]
        m = y >= 0
        true = hard(y[m])
        am, sf, sm, ch = hard(P.argmax(1)), soft(P), summaries(P), change_estimate(P)
        row = dict(subject=n["subject"], night=n["night"], correct=int((P.argmax(1)[m] == y[m]).sum()),
                   scored=int(m.sum()), **sm)
        for k in NAMES:
            row.update({f"true_{k}": true[k], f"argmax_{k}": am[k], f"soft_{k}": sf[k], f"change_{k}": ch[k]})
        rows.append(row)
    return pd.DataFrame(rows)


def within_sd(df, k):
    two = df.groupby("subject").filter(lambda d: len(d) == 2)
    d = two.groupby("subject")[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0])
    return d.std(ddof=1) / np.sqrt(2)


def lopo(R):
    subj = R.subject.to_numpy()
    for k in NAMES:
        F = R[[f"argmax_{k}", f"soft_{k}", "conf", "entropy"]].to_numpy()
        t = R[f"true_{k}"].to_numpy()
        est, hw, sd = np.zeros(len(R)), np.zeros(len(R)), np.zeros(len(R))
        for s in np.unique(subj):
            o, i = subj != s, subj == s
            mu, sg = F[o].mean(0), F[o].std(0) + 1e-9
            # correction fitted on the other people; their own corrected values are in-sample here,
            # so the half-width uses an inner leave-one-person-out over the other people
            model = Ridge(alpha=1.0).fit((F[o] - mu) / sg, t[o])
            est[i] = model.predict((F[i] - mu) / sg)
            inner = np.zeros(o.sum())
            so = subj[o]
            for s2 in np.unique(so):
                oo, ii = so != s2, so == s2
                m2, g2 = F[o][oo].mean(0), F[o][oo].std(0) + 1e-9
                inner[ii] = Ridge(alpha=1.0).fit((F[o][oo] - m2) / g2, t[o][oo]).predict((F[o][ii] - m2) / g2)
            a = np.abs(inner - t[o])
            level = min(np.ceil(rules.COVERAGE * (o.sum() + 1)) / o.sum(), 1)
            hw[i] = np.quantile(a, level)
            sd[i] = within_sd(R[o], k)
        R[f"est_{k}"], R[f"hw_{k}"], R[f"sd_{k}"] = est, hw, sd
    return R


def evaluate(name, R, T):
    acc = R.correct.sum() / R.scored.sum()
    out = {"name": name, "acc": acc}
    lines = [f"## {name}", f"epoch accuracy {acc:.3f} (per night median {np.median(R.correct / R.scored):.3f})"]
    lines.append("metric  bias(corr)  errSD  withinSD  C1        coverage  95% CI        C3     half-width  label")
    for k in NAMES:
        e = R[f"est_{k}"] - R[f"true_{k}"]
        cov = (np.abs(e) <= R[f"hw_{k}"])
        lo, hi = wilson(cov.sum(), len(cov))
        c3 = 0.85 <= cov.mean() <= 0.95
        hw, sd = R[f"hw_{k}"].mean(), R[f"sd_{k}"].mean()
        lab = "not_eligible" if sd >= rules.MEAN[k] else ("reliable" if hw <= sd else "caution")
        c1 = ""
        if k in C1:
            c1 = "pass" if (abs(e.mean()) <= C1[k] and e.std(ddof=1) < sd) else "FAIL"
            out[f"c1_{k}"] = c1 == "pass"
        out[f"c3_{k}"], out[f"sdE_{k}"], out[f"bias_{k}"], out[f"hw_{k}"], out[f"lab_{k}"] = c3, e.std(ddof=1), e.mean(), hw, lab
        lines.append(f"{k:6s}  {e.mean():+7.1f}    {e.std(ddof=1):5.1f}  {sd:6.1f}    {c1:8s}  {cov.mean():5.0%}     [{lo:.0%}, {hi:.0%}]   "
                     f"{'pass' if c3 else 'FAIL':5s}  {hw:6.1f}      {lab}")
    w = R["est_WASO"] - R["true_WASO"]; w0 = R["soft_WASO"] - R["true_WASO"]
    lines.append(f"C2 WASO bias: uncorrected {w0.mean():+.1f} -> corrected {w.mean():+.1f} min ({'pass' if abs(w.mean()) <= 3 else 'FAIL'})")
    # C4 on Sleep-EDF (the 85% threshold is defined for UCDDB; shown here for information)
    for k in NAMES:
        if out[f"lab_{k}"] == "reliable":
            e = np.abs(R[f"est_{k}"] - R[f"true_{k}"])
            lines.append(f"C4 {k}: {np.mean(e <= R[f'sd_{k}']):.0%} of nights within the within-person SD")
    # C5 drug stress test
    two = R.groupby("subject").filter(lambda d: len(d) == 2).sort_values(["subject", "night"])
    g = two.groupby("subject")
    pv = T.pivot(index="subject", columns="drug")
    lines.append("C5 drug test (22 pairs): metric  change bias  [C5a]  threshold  meaningful  caught  false  -> individual change")
    for k in NAMES:
        thr = 1.96 * (g[f"change_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0]) - g[f"true_{k}"].agg(lambda v: v.iloc[1] - v.iloc[0])).std(ddof=1)
        de = pv[(f"true_{k}", "temazepam")] - pv[(f"true_{k}", "placebo")]
        dm = pv[(f"change_{k}", "temazepam")] - pv[(f"change_{k}", "placebo")]
        wsd = within_sd(R, k)
        mean_ful = np.abs(de) > wsd
        rep = np.abs(dm) > thr
        same = np.sign(dm) == np.sign(de)
        caught = int((rep & mean_ful & same).sum()); false = int((rep & ~(mean_ful & same)).sum())
        nm = int(mean_ful.sum())
        bias = (dm - de).mean()
        c5a = "" if k not in C1 else ("pass" if abs(bias) <= C1[k] else "FAIL")
        ok = k in C1 and nm >= 5 and caught / max(nm, 1) >= 0.5 and false <= 2
        out[f"c5_{k}"] = ok
        m, se = dm.mean(), dm.std(ddof=1) / np.sqrt(len(dm)); h = stats.t.ppf(0.975, len(dm) - 1) * se
        lines.append(f"   {k:6s} {bias:+7.1f}      {c5a:5s}  {thr:7.1f}    {nm:3d}        {caught:3d}     {false:3d}    "
                     f"{'validated' if ok else 'not validated'}   group {m:+.1f} [{m-h:+.1f}, {m+h:+.1f}]")
    tacc = T.correct.sum() / T.scored.sum()
    lines.append(f"telemetry epoch accuracy {tacc:.3f}")
    out["tacc"] = tacc
    return out, lines


def main():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    tel = pickle.loads((ROOT / "data/nights_telemetry.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    booster = lgb.Booster(model_file=str(ROOT / "models/lgbm_eeg_eog_v1.txt"))
    for n in cas:
        yp = Y[("cassette", n["subject"], n["night"])]
        assert len(yp["P"]) == len(n["y"]) and (yp["y"] == n["y"]).all(), (n["subject"], n["night"])
        n["team"], n["yasa"] = n["P"], yp["P"]
        n["avg"] = (n["team"] + n["yasa"]) / 2
    for n in tel:
        yp = Y[("telemetry", n["subject"], n["night"])]
        assert len(yp["P"]) == len(n["y"]) and (yp["y"] == n["y"]).all()
        n["team"], n["yasa"] = booster.predict(n["X"]), yp["P"]
        n["avg"] = (n["team"] + n["yasa"]) / 2
    secs = np.array([v["seconds"] for v in Y.values()])
    res, text = {}, [f"Stager trial, {len(cas)} healthy nights / {len({n['subject'] for n in cas})} people "
                     f"(leave-one-person-out) and {len(tel)} drug-study nights", ""]
    for key, name in (("team", "Team model (LightGBM, EEG+EOG)"), ("yasa", "YASA 0.8.1 (zero-shot, EEG+EOG, age, sex)"),
                      ("avg", "Exploratory: average of team and YASA probabilities (not a frozen option)")):
        R = lopo(night_rows(cas, key))
        T = night_rows(tel, key)
        T["drug"] = [n["drug"] for n in tel]
        res[key], lines = evaluate(name, R, T)
        text += lines + [""]
        print("\n".join(lines), flush=True)
    text.append(f"YASA staging time per night: median {np.median(secs):.1f} s, max {secs.max():.1f} s (C7 limit 60 s, includes no file loading)")
    t, yv = res["team"], res["yasa"]
    c3 = all(yv[f"c3_{k}"] for k in NAMES)
    c1 = all(yv[f"c1_{k}"] or not t[f"c1_{k}"] for k in C1) and all(yv[f"sdE_{k}"] <= t[f"sdE_{k}"] for k in C1)
    text += ["", "Selection rule (frozen): YASA replaces the team model if its ranges meet C3 for every metric and its",
             "TST and SE meet C1 at least as well (C1 passed wherever the team model passes, error SD not larger).",
             f"  YASA C3 for all metrics: {'yes' if c3 else 'no'}; C1 at least as well: {'yes' if c1 else 'no'}",
             f"  Decision: {'YASA becomes the default stager' if (c3 and c1) else 'the team model stays the default stager'}"]
    (ROOT / "results/stager_trial.txt").write_text("\n".join(text) + "\n")
    print("\n".join(text[-6:]))


if __name__ == "__main__":
    main()
