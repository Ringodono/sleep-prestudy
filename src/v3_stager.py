"""v3 step 3b: the stager, chosen by nested cross-validation over Sleep-EDF + UCDDB + DOD-H
(docs/rules/protokol_v3.md; window rule from step 3a: whole-night-trained finder, last sleep + 30 min).

Candidates (15) = training data x YASA weight; stager P = (1 - w) * night-normalised LightGBM + w * YASA
  train  'sedf'        Sleep-EDF training people only (v2.1)
         'multi_eq'    all three datasets' training people, each dataset given equal total weight
         'multi_prop'  all three, every epoch weighted equally
  w      0, 0.25, 0.5 (v2.1), 0.75, 1 (YASA alone)
Selection (fixed before any result): mean over the datasets of (MAE_TST / within-person SD_TST +
MAE_SE / within-person SD_SE) / 2, on inner out-of-fold nights of the training people only
(5 person-wise inner folds). Datasets count equally so that Sleep-EDF does not dominate.
Inner nights use the windows already cached with their YASA probabilities (Sleep-EDF: pilot windows,
using only training people's labels; UCDDB/DOD-H: product windows), so no YASA re-run is needed.
Outer folds (persons): Sleep-EDF people keep the pilot's 10 folds; UCDDB and DOD-H nights (one person each)
are sorted by record id and dealt to folds 0..9 in turn. Outer test nights use the product windows of
step 3a and the YASA probabilities computed on them; truth = reference stages in the same window.
The v2.1 stager (sedf, w = 0.5) is always evaluated on the same outer folds as the comparison.

  .venv\\Scripts\\python.exe -I -u src/v3_stager.py run        # -> data/v3/stager.pkl
  .venv\\Scripts\\python.exe -I -u src/v3_stager.py evaluate   # -> results/v3_stager.txt
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import rules  # noqa: E402
from sleeprc.metrics import NAMES, change_estimate, hard, summaries  # noqa: E402
from sleeprc.stager import night_norm  # noqa: E402
from v3_baseline import PARAMS, level, load_full, pilot_folds  # noqa: E402

V3 = ROOT / "data/v3"
TRAINS = ("sedf", "multi_eq", "multi_prop")
WEIGHTS = (0.0, 0.25, 0.5, 0.75, 1.0)
CANDIDATES = [(t, w) for t in TRAINS for w in WEIGHTS]
V21 = ("sedf", 0.5)
DATASETS = ("sleepedf", "ucddb", "dod")


def cname(c):
    return f"{c[0]} w={c[1]:g}"


def load():
    """Per person-night: inner view (cached window) and outer view (product window of step 3a)."""
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    full = {(d["subject"], d["night"]): d for d in load_full()}
    R = pickle.loads((V3 / "window_staged.pkl").read_bytes())
    ext_old = {(n["dataset"], n["record"]): n for n in pickle.loads((ROOT / "data/external_nights.pkl").read_bytes())}
    ext = {(e["dataset"], e["record"]): e for e in (pickle.loads(p.read_bytes()) for p in sorted((V3 / "ext_full").glob("*.pkl")))}
    fold = pilot_folds(cas)
    nights = []
    for c in cas:
        key = (c["subject"], c["night"])
        yp = Y[("cassette", *key)]
        assert len(yp["P"]) == len(c["y"])
        r, f = R[("sleepedf", *key)], full[key]
        nights.append(dict(dataset="sleepedf", person=("sleepedf", c["subject"]), fold=fold[c["subject"]],
                           Xi=night_norm(c["X"]), yi=c["y"], Yi=yp["P"],
                           Xo=night_norm(f["X"][r["a"]:r["b"]]), yo=f["y"][r["a"]:r["b"]], Yo=r["P_yasa"]))
    for ds in ("ucddb", "dod"):
        for i, rid in enumerate(sorted(k[1] for k in ext if k[0] == ds)):
            n, e, r = ext_old[(ds, rid)], ext[(ds, rid)], R[(ds, rid)]
            nights.append(dict(dataset=ds, person=(ds, rid), fold=i % 10,
                               Xi=night_norm(n["X"]), yi=n["y"], Yi=n["P_yasa"],
                               Xo=night_norm(e["X"][r["a"]:r["b"]]), yo=e["y"][r["a"]:r["b"]], Yo=r["P_yasa"]))
    return nights


def train(nights, kind):
    import lightgbm as lgb
    use = [n for n in nights if kind != "sedf" or n["dataset"] == "sleepedf"]
    X = np.vstack([n["Xi"][n["yi"] >= 0] for n in use])
    y = np.concatenate([n["yi"][n["yi"] >= 0] for n in use])
    w = None
    if kind == "multi_eq":
        size = {}
        for n in use:
            size[n["dataset"]] = size.get(n["dataset"], 0) + int((n["yi"] >= 0).sum())
        w = np.concatenate([np.full(int((n["yi"] >= 0).sum()), 1.0 / size[n["dataset"]]) for n in use])
        w *= len(y) / w.sum()
    return lgb.LGBMClassifier(**PARAMS).fit(X, y, sample_weight=w)


def errors(P, y):
    e, t = change_estimate(P), hard(y[y >= 0])
    return {k: e[k] - t[k] for k in NAMES}


def score(rows):
    """rows: (dataset, err dict). Mean over datasets of the normalised TST/SE MAE."""
    s = []
    for ds in {r[0] for r in rows}:
        E = [r[1] for r in rows if r[0] == ds]
        s.append((np.mean([abs(e["TST"]) for e in E]) / rules.WITHIN_SD["TST"] +
                  np.mean([abs(e["SE"]) for e in E]) / rules.WITHIN_SD["SE"]) / 2)
    return float(np.mean(s))


def choose(nights):
    from sklearn.model_selection import GroupKFold
    ids = {p: i for i, p in enumerate(sorted({str(n["person"]) for n in nights}))}  # stable across runs
    g = np.array([ids[str(n["person"])] for n in nights])
    rows = {c: [] for c in CANDIDATES}
    for tr, te in GroupKFold(5).split(nights, groups=g):
        models = {t: train([nights[i] for i in tr], t) for t in TRAINS}
        for i in te:
            n = nights[i]
            Pm = {t: m.predict_proba(n["Xi"]) for t, m in models.items()}
            for c in CANDIDATES:
                rows[c].append((n["dataset"], errors((1 - c[1]) * Pm[c[0]] + c[1] * n["Yi"], n["yi"])))
    sc = {c: score(r) for c, r in rows.items()}
    return min(sc, key=sc.get), sc


def run():
    nights = load()
    out = dict(choice={}, scores={}, outer=[])
    for k in range(10):
        tr = [n for n in nights if n["fold"] != k]
        best, sc = choose(tr)
        out["choice"][k], out["scores"][k] = best, sc
        kinds = {best[0], V21[0]}
        models = {t: train(tr, t) for t in kinds}
        for n in nights:
            if n["fold"] != k:
                continue
            for label, c in (("v3", best), ("v2.1", V21)):
                P = (1 - c[1]) * models[c[0]].predict_proba(n["Xo"]) + c[1] * n["Yo"]
                yo = n["yo"]
                out["outer"].append(dict(dataset=n["dataset"], person=n["person"][1], fold=k, variant=label, cand=cname(c),
                                         acc=float(np.mean(P.argmax(1)[yo >= 0] == yo[yo >= 0])),
                                         entropy=summaries(P)["entropy"], **{f"err_{m}": v for m, v in errors(P, yo).items()}))
        print(f"outer fold {k}: chose {cname(best)} (inner score {sc[best]:.3f}; v2.1 {sc[V21]:.3f})", flush=True)
    best, sc = choose(nights)
    out["final"], out["final_scores"] = best, sc
    print(f"final (all people): {cname(best)}; " + ", ".join(f"{cname(c)} {v:.3f}" for c, v in sorted(sc.items(), key=lambda t: t[1])), flush=True)
    (V3 / "stager.pkl").write_bytes(pickle.dumps(out))


def evaluate():
    from stager_trial import wilson
    S = pickle.loads((V3 / "stager.pkl").read_bytes())
    D = pd.DataFrame(S["outer"])
    D.to_csv(ROOT / "results/v3_stager_nights.csv", index=False)
    L = ["v3 step 3b: stager by nested CV over Sleep-EDF + UCDDB + DOD-H (docs/rules/protokol_v3.md)",
         "Window: step 3a rule. Outer: person-wise 10 folds over all three datasets; UCDDB/DOD-H exploratory (seen before).",
         "Choice per outer fold: " + ", ".join(f"{k}:{cname(c)}" for k, c in S["choice"].items()),
         "Final choice (all people): " + cname(S["final"]),
         "Inner scores, all people: " + ", ".join(f"{cname(c)} {v:.3f}" for c, v in sorted(S["final_scores"].items(), key=lambda t: t[1])),
         "", "Normalised score (selection criterion) on the OUTER nights:"]
    for v in ("v2.1", "v3"):
        d = D[D.variant == v]
        L.append(f"  {v:5s} {score([(r.dataset, {'TST': r.err_TST, 'SE': r.err_SE}) for r in d.itertuples()]):.3f}")
    L.append("")
    for ds in DATASETS:
        for v in ("v2.1", "v3"):
            d = D[(D.dataset == ds) & (D.variant == v)]
            L.append(f"## {ds} / {v}: {len(d)} nights, epoch accuracy {d.acc.mean():.3f}")
            persons = d.person.astype(str).to_numpy()
            for k in NAMES:
                e = d[f"err_{k}"].to_numpy()
                sd = rules.WITHIN_SD[k]
                lc = np.zeros(len(e), bool); hs = []
                for p in np.unique(persons):
                    o, i = persons != p, persons == p
                    h = np.quantile(np.abs(e[o]), level(o.sum())); hs.append(h); lc[i] = np.abs(e[i]) <= h
                c1 = "" if k not in ("TST", "SE") else ("pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < sd else "FAIL")
                c4 = f"C4 {np.mean(np.abs(e) <= sd):.0%}" if k in ("TST", "SE") else ""
                L.append(f"  {k:5s} bias {e.mean():+6.1f}  SD {e.std(ddof=1):6.1f}  MAE {np.abs(e).mean():6.1f}  {c1:4s}  "
                         f"LOPO hw {np.mean(hs):6.1f} cov {lc.mean():4.0%}  {c4}")
            L.append("")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_stager.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    {"run": run, "evaluate": evaluate}[sys.argv[1]]()
