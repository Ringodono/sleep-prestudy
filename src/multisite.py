"""Multi-site training (lesson of U-Sleep, Perslev et al. 2021): does training on several sites
remove the site offset seen in UCDDB and DOD-H?

Leave-one-dataset-out over Sleep-EDF (153 nights), UCDDB (25) and DOD-H (25): the night-normalised
LightGBM is trained on two datasets (each dataset given equal total weight) and tested on the third;
its probabilities are averaged with YASA, as in v2. Baseline: v2 (normalised model trained on
Sleep-EDF only, + YASA; for Sleep-EDF itself its out-of-fold version). Metrics on the held-out set:
epoch accuracy and the uncorrected (soft) TST and SE error, bias and SD, so the site offset is visible
before any correction. Exploratory: all three datasets have been seen.
Run: .venv/bin/python src/multisite.py
"""
import pickle
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc.metrics import hard, soft  # noqa: E402
from sleeprc.stager import night_norm  # noqa: E402
from v2_candidates import PARAMS  # noqa: E402


def load():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    V = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes())
    sets = {"sleepedf": [], "ucddb": [], "dod": []}
    for n in cas:
        k = ("cassette", n["subject"], n["night"])
        sets["sleepedf"].append(dict(X=night_norm(n["X"]), y=n["y"], P_yasa=Y[k]["P"], P_v2=(V[k] + Y[k]["P"]) / 2))
    for n in pickle.loads((ROOT / "data/external_nights.pkl").read_bytes()):
        sets[n["dataset"]].append(dict(X=night_norm(n["X"]), y=n["y"], P_yasa=n["P_yasa"], P_v2=n["P_v2"]))
    return sets


def scores(nights, key):
    correct = scored = 0
    err = {"TST": [], "SE": []}
    for n in nights:
        P, y = n[key], n["y"]
        m = y >= 0
        correct += (P.argmax(1)[m] == y[m]).sum(); scored += m.sum()
        est, true = soft(P), hard(y[m])
        for k in err:
            err[k].append(est[k] - true[k])
    e = {k: np.array(v) for k, v in err.items()}
    return correct / scored, e


def main():
    sets = load()
    lines = ["Multi-site training, leave-one-dataset-out (exploratory). Uncorrected soft estimates.",
             "held out   model                    accuracy   TST bias  TST SD   SE bias  SE SD"]
    for held in sets:
        train = [d for d in sets if d != held]
        X = np.vstack([n["X"][n["y"] >= 0] for d in train for n in sets[d]])
        y = np.concatenate([n["y"][n["y"] >= 0] for d in train for n in sets[d]])
        sizes = {d: sum((n["y"] >= 0).sum() for n in sets[d]) for d in train}
        w = np.concatenate([np.full((n["y"] >= 0).sum(), 1.0 / sizes[d]) for d in train for n in sets[d]])
        model = lgb.LGBMClassifier(**PARAMS).fit(X, y, sample_weight=w * len(y) / len(train))
        for n in sets[held]:
            n["P_ms"] = (model.predict_proba(n["X"]) + n["P_yasa"]) / 2
        for key, name in (("P_v2", "v2 (Sleep-EDF only)"), ("P_ms", f"multi-site ({'+'.join(train)})")):
            acc, e = scores(sets[held], key)
            lines.append(f"{held:9s}  {name:28s} {acc:6.3f}   {e['TST'].mean():+7.1f}  {e['TST'].std(ddof=1):6.1f}   "
                         f"{e['SE'].mean():+6.1f}  {e['SE'].std(ddof=1):5.1f}")
        print("\n".join(lines[-2:]), flush=True)
    (ROOT / "results/multisite.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
