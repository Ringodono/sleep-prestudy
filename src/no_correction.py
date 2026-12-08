"""Follow-up to results/multisite.txt: is the site offset produced by the per-night correction?

Compares, for the v2 stager, the frozen pipeline (ridge correction fitted on Sleep-EDF) with a
variant without correction: estimate = soft value (SOL: first sleep epoch), 90% half-width = conformal
quantile of the absolute soft error on Sleep-EDF (leave-one-person-out there). Criteria C1, C3, C4 on
all three datasets. Exploratory (all datasets have been seen).
Run: .venv/bin/python src/no_correction.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import rules  # noqa: E402
from sleeprc.metrics import NAMES, change_estimate, hard, soft, summaries  # noqa: E402
from stager_trial import wilson  # noqa: E402


def rows(nights, subj_key):
    out = []
    for n in nights:
        P, y = n["P"], n["y"]
        m = y >= 0
        out.append(dict(subject=n[subj_key], true=hard(y[m]), est=change_estimate(P), am=hard(P.argmax(1)),
                        sf=soft(P), sm=summaries(P)))
    return out


def feats(r, k):
    return np.array([r["am"][k], r["sf"][k], r["sm"]["conf"], r["sm"]["entropy"]])


def level(n):
    return min(np.ceil(0.9 * (n + 1)) / n, 1)


def main():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    V = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes())
    sed = [dict(subject=n["subject"], y=n["y"], P=(V[("cassette", n["subject"], n["night"])] + Y[("cassette", n["subject"], n["night"])]["P"]) / 2) for n in cas]
    ext = pickle.loads((ROOT / "data/external_nights.pkl").read_bytes())
    data = {"sleepedf": rows(sed, "subject")}
    for ds in ("ucddb", "dod"):
        data[ds] = rows([dict(record=n["record"], y=n["y"], P=n["P_v2"]) for n in ext if n["dataset"] == ds], "record")
    S = data["sleepedf"]; subj = np.array([r["subject"] for r in S])
    lines = ["v2 stager: frozen ridge correction vs no correction (exploratory)", ""]
    export = []
    for variant in ("correction", "none"):
        lines += [f"## {variant}", "dataset   metric  bias    errSD  C1     coverage [95% CI]   C3     C4 (reliable)  half-width"]
        for k in NAMES:
            Fs = np.array([feats(r, k) for r in S]); ts = np.array([r["true"][k] for r in S])
            if variant == "correction":
                mu, sg = Fs.mean(0), Fs.std(0) + 1e-9
                model = Ridge(alpha=1.0).fit((Fs - mu) / sg, ts)
                est_s = np.zeros(len(S))
                for s in np.unique(subj):  # LOPO on Sleep-EDF
                    o, i = subj != s, subj == s
                    m2, g2 = Fs[o].mean(0), Fs[o].std(0) + 1e-9
                    est_s[i] = Ridge(alpha=1.0).fit((Fs[o] - m2) / g2, ts[o]).predict((Fs[i] - m2) / g2)
                predict = lambda F: model.predict((F - mu) / sg)
            else:
                est_s = np.array([r["est"][k] for r in S])
                predict = lambda F, k=k: None
            a = np.abs(est_s - ts)
            hw = float(np.quantile(a, level(len(a))))
            sd = rules.WITHIN_SD[k]
            lab = "not_eligible" if sd >= rules.MEAN[k] else ("reliable" if hw <= sd else "caution")
            for ds, R in data.items():
                t = np.array([r["true"][k] for r in R])
                if ds == "sleepedf":
                    e = est_s - t
                elif variant == "correction":
                    e = predict(np.array([feats(r, k) for r in R])) - t
                else:
                    e = np.array([r["est"][k] for r in R]) - t
                ids = [r["subject"] for r in R]
                for i, (rid, ee, tt) in enumerate(zip(ids, e, t)):
                    export.append(dict(dataset=ds, night_index=i, record=rid, metric=k, variant=variant,
                                       expert=round(float(tt), 2), estimate=round(float(tt + ee), 2), error=round(float(ee), 2),
                                       half_width=round(hw, 2)))
                cov = np.abs(e) <= hw
                lo, hi = wilson(int(cov.sum()), len(cov))
                c1 = "" if k not in ("TST", "SE") else ("pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < sd else "FAIL")
                c4 = f"{np.mean(np.abs(e) <= sd):.0%}" if lab == "reliable" else ""
                lines.append(f"{ds:9s} {k:6s} {e.mean():+6.1f}  {e.std(ddof=1):6.1f}  {c1:5s}  {cov.mean():5.0%} [{lo:.0%}, {hi:.0%}]  "
                             f"{'pass' if 0.80 <= cov.mean() <= 0.95 else 'FAIL':5s}  {c4:13s}  {hw:5.1f} ({lab})")
        lines.append("")
    (ROOT / "results/no_correction.txt").write_text("\n".join(lines) + "\n")
    import pandas as pd
    pd.DataFrame(export).to_csv(ROOT / "results/per_night_v2.csv", index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
