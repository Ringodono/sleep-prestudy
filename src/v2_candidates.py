"""Improvement candidates after the Week 10 trial (exploratory on Sleep-EDF; clean test = UCDDB).

norm      team features + the same features z-scored within the night (robust: median / IQR),
          as YASA does; removes person- and device-specific signal amplitude
Candidates compared with the same trust layer as src/stager_trial.py:
  team (v1), yasa, avg(team, yasa), norm, avg(norm, yasa).
Probabilities are cached in data/v2_probs.pkl.
Run: .venv/bin/python src/v2_candidates.py
"""
import pickle
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from common import cross_predict  # noqa: E402
from stager_trial import evaluate, lopo, night_rows  # noqa: E402

PARAMS = dict(n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20, subsample=0.8,
              subsample_freq=1, colsample_bytree=0.5, random_state=0, deterministic=True, force_col_wise=True, verbose=-1)


def night_norm(X):
    med = np.median(X, 0)
    iqr = np.subtract(*np.percentile(X, [75, 25], 0))
    return np.hstack([X, (X - med) / (iqr + 1e-6)]).astype(np.float32)


def probs():
    path = ROOT / "data/v2_probs.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    tel = pickle.loads((ROOT / "data/nights_telemetry.pkl").read_bytes())
    Xn = [night_norm(n["X"]) for n in cas]
    lab = [n["y"] >= 0 for n in cas]
    X = np.vstack([x[m] for x, m in zip(Xn, lab)])
    y = np.concatenate([n["y"][m] for n, m in zip(cas, lab)])
    g = np.concatenate([[n["subject"]] * m.sum() for n, m in zip(cas, lab)])
    P = cross_predict(X, y, g, folds=10)
    out, start = {}, 0
    for n, x, m in zip(cas, Xn, lab):
        full = np.full((len(n["y"]), 5), np.nan)
        full[m] = P[start:start + m.sum()]
        start += m.sum()
        bad = np.isnan(full).any(1)
        if bad.any():
            idx = np.flatnonzero(~bad)
            for i in np.flatnonzero(bad):
                full[i] = full[idx[np.argmin(np.abs(idx - i))]]
        out[("cassette", n["subject"], n["night"])] = full
    model = lgb.LGBMClassifier(**PARAMS).fit(X, y)
    for n in tel:
        out[("telemetry", n["subject"], n["night"])] = model.predict_proba(night_norm(n["X"]))
    model.booster_.save_model(str(ROOT / "models/lgbm_eeg_eog_norm_v2.txt"))
    path.write_bytes(pickle.dumps(out))
    return out


def main():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    tel = pickle.loads((ROOT / "data/nights_telemetry.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    N = probs()
    booster = lgb.Booster(model_file=str(ROOT / "models/lgbm_eeg_eog_v1.txt"))
    for kind, nights in (("cassette", cas), ("telemetry", tel)):
        for n in nights:
            key = (kind, n["subject"], n["night"])
            n["team"] = n["P"] if kind == "cassette" else booster.predict(n["X"])
            n["yasa"], n["norm"] = Y[key]["P"], N[key]
            n["avg"] = (n["team"] + n["yasa"]) / 2
            n["norm_yasa"] = (n["norm"] + n["yasa"]) / 2
    rows, text = [], []
    for key, name in (("team", "team v1"), ("yasa", "YASA"), ("avg", "avg(team, YASA)"),
                      ("norm", "team + night normalisation"), ("norm_yasa", "avg(normalised team, YASA)")):
        R = lopo(night_rows(cas, key))
        T = night_rows(tel, key)
        T["drug"] = [n["drug"] for n in tel]
        res, lines = evaluate(name, R, T)
        text += lines + [""]
        rows.append(dict(candidate=name, acc_healthy=res["acc"], acc_drug=res["tacc"],
                         **{f"{m}_{k}": res[f"{m}_{k}"] for k in ("TST", "SE") for m in ("sdE", "hw", "lab")},
                         C3_all=all(res[f"c3_{k}"] for k in ("TST", "SE", "SOL", "WASO", "REM", "N3"))))
        print(name, "done", flush=True)
    S = pd.DataFrame(rows)
    text = ["Improvement candidates (exploratory on Sleep-EDF and the drug study; clean test = UCDDB)", "",
            S.round(3).to_string(index=False), ""] + text
    (ROOT / "results/v2_candidates.txt").write_text("\n".join(text) + "\n")
    print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
