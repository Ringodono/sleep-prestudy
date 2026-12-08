"""Build the default stager and correction in models/ from the cached pilot data.

Stager: LightGBM with the pilot's settings, trained on every scored epoch of the
153 Sleep-EDF cassette nights (the same model as the pilot's 'transfer' model).
Correction: per-metric ridge regression fitted on out-of-fold probabilities of the
same nights (data/reliability_edf.csv, produced by src/reliability.py), so the
correction never sees in-sample stager output.
Run from the repository root: python scripts/train_default.py
"""
import json
import pickle
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.metrics import NAMES  # noqa: E402

nights = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
X = np.vstack([n["X"][n["y"] >= 0] for n in nights])
y = np.concatenate([n["y"][n["y"] >= 0] for n in nights])
model = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20,
                           subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=0,
                           deterministic=True, force_col_wise=True, verbose=-1).fit(X, y)
(ROOT / "models").mkdir(exist_ok=True)
model.booster_.save_model(str(ROOT / "models/lgbm_eeg_eog_v1.txt"))

R = pd.read_csv(ROOT / "data/reliability_edf.csv")
params = {}
for k in NAMES:
    F = R[[f"argmax_{k}", f"soft_{k}", "conf", "entropy"]].to_numpy()
    mu, sd = F.mean(0), F.std(0)
    ridge = Ridge(alpha=1.0).fit((F - mu) / (sd + 1e-9), R[f"true_{k}"])
    params[k] = dict(mean=mu.tolist(), sd=sd.tolist(), coef=ridge.coef_.tolist(), intercept=float(ridge.intercept_))
params["_source"] = f"ridge(alpha=1) on {len(R)} nights / {R.subject.nunique()} people, out-of-fold probabilities"
(ROOT / "models/correction_v1.json").write_text(json.dumps(params, indent=2) + "\n")
print(f"stager: {len(y)} epochs from {len(nights)} nights; correction: {len(R)} nights")
