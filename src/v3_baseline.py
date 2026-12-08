"""v3 step 1-2: honest Sleep-EDF evaluation of the frozen v2.1 method (docs/rules/protokol_v3.md, S1-S3).

The pilot's Sleep-EDF numbers used a window that ends 30 min after the EXPERT's last sleep epoch, and the
v2 normalisation and YASA ran on that window. The product cannot see the expert. Here every test night goes
through the product pipeline exactly, with models trained only on other people:

  folds     the pilot's 10 subject-wise folds (GroupKFold over the cached cassette epochs, as src/nights.py)
  per fold  v1 window finder and the night-normalised v2 model are retrained on the training people with the
            pilot's settings and training windows (training may use expert labels; testing never does)
  per test  features of the WHOLE recording -> v1 probabilities -> window = lights-off to 30 min after the
  night     last predicted sleep epoch (sleeprc.report.analysis_window) -> v2 = mean(norm model on that
            window, YASA on that window) -> quality gate on that window
  truth     expert metrics in the same product window, unscored epochs dropped (as in the UCDDB/DOD scoring)
  ranges    coverage of the frozen v2.1 half-widths, and leave-one-person-out half-widths (S3)

Stages (each cached, re-runnable):
  .venv\\Scripts\\python.exe -I src/v3_baseline.py features   # whole-night features, ~153 EDF reads
  .venv\\Scripts\\python.exe -I src/v3_baseline.py stage      # fold models, windows, YASA
  .venv\\Scripts\\python.exe -I src/v3_baseline.py evaluate   # -> results/v3_baseline.txt, results/v3_baseline_nights.csv
"""
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import rules, rules_v21  # noqa: E402
from sleeprc.metrics import NAMES, change_estimate, hard, summaries  # noqa: E402

EDF = ROOT / "data/raw/sleep-edfx"
FULL = ROOT / "data/v3/full"
STAGED = ROOT / "data/v3/baseline_staged.pkl"
CH = ("EEG Fpz-Cz", "EOG horizontal")
CODE = {"Sleep stage W": 0, "Sleep stage 1": 1, "Sleep stage 2": 2,
        "Sleep stage 3": 3, "Sleep stage 4": 3, "Sleep stage R": 4}
PARAMS = dict(n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20, subsample=0.8,
              subsample_freq=1, colsample_bytree=0.5, random_state=0, deterministic=True, force_col_wise=True, verbose=-1)


def sheet():
    sc = pd.read_excel(EDF / "SC-subjects.xls", engine="xlrd")
    return {(int(r.subject), int(r.night)): (r.LightsOff, int(r.age), r["sex (F=1)"] != 1) for _, r in sc.iterrows()}


def psg_files():
    return sorted((EDF / "sleep-cassette").glob("*-PSG.edf"))


# ---------------------------------------------------------------- features
def feature_job(args):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    psg, off, age, male = args
    from common import read_hypnogram
    from sleeprc.edf import load_recording
    from sleeprc.features import channel_features
    out = FULL / (psg.name[:7] + ".pkl")
    if out.exists():
        return psg.name, "cached"
    rec = load_recording(psg, CH)
    n = rec.n_epochs(CH[0])
    X = np.hstack([channel_features(*rec.signals[c], n) for c in CH]).astype(np.float32)
    y = np.full(n, -1)
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    for onset, duration, lab in read_hypnogram(hyp):
        a = int(onset // 30)
        y[a:a + int(duration // 30)] = CODE.get(lab, -1)
    d = dict(file=psg.name, subject=int(psg.name[3:5]), night=int(psg.name[5]), X=X, y=y,
             a0=rec.epoch_at(off), age=age, male=male)
    out.write_bytes(pickle.dumps(d))
    return psg.name, f"{n} epochs"


def features():
    FULL.mkdir(parents=True, exist_ok=True)
    sh = sheet()
    jobs = [(p, *sh[(int(p.name[3:5]), int(p.name[5]))]) for p in psg_files()]
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (name, status) in enumerate(pool.map(feature_job, jobs), 1):
            print(f"{i}/{len(jobs)} {name} {status}", flush=True)
    # alignment check against the pilot cache: same features on the pilot's own window
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    worst = 0.0
    for c in cas[:5]:
        f = pickle.loads(next(FULL.glob(f"SC4{c['subject']:02d}{c['night']}*.pkl")).read_bytes())
        a = f["a0"]
        seg = f["X"][a:a + len(c["X"])]
        worst = max(worst, float(np.nanmax(np.abs(seg - c["X"]))), float(np.abs(f["y"][a:a + len(c["y"])] - c["y"]).max()))
    print(f"alignment with pilot cache (5 nights): largest difference {worst:.2e}")


def load_full():
    nights = [pickle.loads(p.read_bytes()) for p in sorted(FULL.glob("*.pkl"))]
    return sorted(nights, key=lambda d: d["file"])


# ---------------------------------------------------------------- stage
def pilot_folds(cas):
    """Subject -> fold index, reproducing the pilot's GroupKFold(10) over scored cassette epochs."""
    from sklearn.model_selection import GroupKFold
    lab = [n["y"] >= 0 for n in cas]
    g = np.concatenate([[n["subject"]] * m.sum() for n, m in zip(cas, lab)])
    fold = {}
    for k, (_, test) in enumerate(GroupKFold(10).split(np.zeros(len(g)), np.zeros(len(g)), g)):
        for s in np.unique(g[test]):
            fold[int(s)] = k
    return fold


def yasa_job(args):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    file, a, b, age, male = args
    from sleeprc.edf import Recording, load_recording
    from sleeprc.quality import check
    from sleeprc.stager import YasaStager
    rec = load_recording(EDF / "sleep-cassette" / file, CH)
    cropped = {}
    for c in CH:
        x, fs = rec.signals[c]
        step = int(round(30 * fs))
        cropped[c] = (x[a * step:b * step], fs)
    P = YasaStager(*CH, age=age, male=male).predict_proba(Recording(rec.path, rec.start, cropped))
    q = check(rec, CH, a, b)
    return file, P, dict(passed=bool(q["passed"]), reasons=q["reasons"])


def stage():
    import lightgbm as lgb
    from sleeprc.report import analysis_window
    from sleeprc.stager import night_norm
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    V = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes())
    full = {(d["subject"], d["night"]): d for d in load_full()}
    assert len(full) == len(cas) == 153, (len(full), len(cas))
    fold = pilot_folds(cas)
    out, repro = {}, []
    for k in range(10):
        tr = [c for c in cas if fold[c["subject"]] != k]
        te = [c for c in cas if fold[c["subject"]] == k]
        m = [c["y"] >= 0 for c in tr]
        y = np.concatenate([c["y"][mm] for c, mm in zip(tr, m)])
        v1 = lgb.LGBMClassifier(**PARAMS).fit(np.vstack([c["X"][mm] for c, mm in zip(tr, m)]), y)
        nm = lgb.LGBMClassifier(**PARAMS).fit(np.vstack([night_norm(c["X"])[mm] for c, mm in zip(tr, m)]), y)
        for c in te:
            f = full[(c["subject"], c["night"])]
            P1 = v1.predict_proba(f["X"])
            a, b = analysis_window(P1, f["a0"], None)
            out[(c["subject"], c["night"])] = dict(file=f["file"], subject=c["subject"], night=c["night"], fold=k,
                                                  a=a, b=b, a0=f["a0"], P1=P1, P_norm=nm.predict_proba(night_norm(f["X"][a:b])),
                                                  age=f["age"], male=f["male"])
            # reproduction check: same fold model on the pilot's window must give the cached v2 probabilities
            # (exact equality is not expected across platforms: borderline splits flip on a few epochs)
            pr, old = nm.predict_proba(night_norm(c["X"])), V[("cassette", c["subject"], c["night"])]
            repro.append((float(np.abs(pr - old).mean()), float(np.mean(pr.argmax(1) == old.argmax(1)))))
        print(f"fold {k}: {len(te)} test nights", flush=True)
    r = np.array(repro)
    print(f"reproduction of the pilot's out-of-fold v2 model: mean |dP| {r[:, 0].mean():.4f}, "
          f"argmax agreement {r[:, 1].mean():.4f}")
    jobs = [(o["file"], o["a"], o["b"], o["age"], o["male"]) for o in out.values()]
    by_file = {o["file"]: key for key, o in out.items()}
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (file, P, q) in enumerate(pool.map(yasa_job, jobs), 1):
            o = out[by_file[file]]
            o["P_yasa"], o["quality"] = P, q
            if i % 10 == 0 or i == len(jobs):
                print(f"YASA {i}/{len(jobs)}", flush=True)
    STAGED.parent.mkdir(parents=True, exist_ok=True)
    STAGED.write_bytes(pickle.dumps(out))


# ---------------------------------------------------------------- evaluate
def level(n):
    return min(np.ceil(0.9 * (n + 1)) / n, 1)


def evaluate():
    from stager_trial import wilson
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
    V = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes())
    S = pickle.loads(STAGED.read_bytes())
    full = {(d["subject"], d["night"]): d for d in load_full()}
    rows = []
    for c in cas:
        key = (c["subject"], c["night"])
        o, f = S[key], full[key]
        # pilot (leaky) number, as frozen in v2.1
        Pp = (V[("cassette", *key)] + Y[("cassette", *key)]["P"]) / 2
        yp = c["y"]
        # honest product pipeline
        P = (o["P_norm"] + o["P_yasa"]) / 2
        yw = f["y"][o["a"]:o["b"]]
        exp_end = int(np.flatnonzero(f["y"] > 0)[-1]) + 61
        r = dict(file=o["file"], subject=key[0], night=key[1], fold=o["fold"], passed=o["quality"]["passed"],
                 win_min=(o["b"] - o["a"]) / 2, expert_win_min=(min(exp_end, len(f["y"])) - o["a0"]) / 2,
                 end_shift_min=(o["b"] - min(exp_end, len(f["y"]))) / 2,
                 entropy=summaries(P)["entropy"], entropy_pilot=summaries(Pp)["entropy"],
                 acc=float(np.mean(P.argmax(1)[yw >= 0] == yw[yw >= 0])),
                 acc_pilot=float(np.mean(Pp.argmax(1)[yp >= 0] == yp[yp >= 0])))
        e_h, t_h = change_estimate(P), hard(yw[yw >= 0])
        e_p, t_p = change_estimate(Pp), hard(yp[yp >= 0])
        for k in NAMES:
            r[f"true_{k}"], r[f"est_{k}"], r[f"err_{k}"] = t_h[k], e_h[k], e_h[k] - t_h[k]
            r[f"perr_{k}"] = e_p[k] - t_p[k]
        rows.append(r)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "results/v3_baseline_nights.csv", index=False)

    L = ["v3 baseline: frozen v2.1 method on Sleep-EDF, pilot window vs product window (docs/rules/protokol_v3.md)",
         f"153 nights / {D.subject.nunique()} people; models retrained per fold on the training people only.",
         f"Quality gate passed: {D.passed.sum()}/153 (failed nights stay in the tables; product would withhold them)", "",
         "## Window",
         f"product window length  median {D.win_min.median():.0f} min (pilot/expert window {D.expert_win_min.median():.0f} min)",
         f"window end minus expert end: median {D.end_shift_min.median():+.1f} min, "
         f"|shift| > 60 min on {np.sum(D.end_shift_min.abs() > 60)} nights, > 180 min on {np.sum(D.end_shift_min.abs() > 180)}",
         f"epoch accuracy: pilot window {D.acc_pilot.mean():.3f}, product window {D.acc.mean():.3f}", "",
         "## Errors and frozen criteria (C1: |bias| <= 10 min TST / 2 pts SE and SD < within-person SD;",
         "##   C3: coverage of the 90% range in 80-95%; C4: >= 85% of nights within the within-person SD, 'reliable' metrics)",
         "metric  pilot bias/SD     product bias/SD   C1    frozen hw  coverage [95% CI]   C3    LOPO hw  LOPO cov  C4"]
    subj = D.subject.to_numpy()
    for k in NAMES:
        e, pe = D[f"err_{k}"].to_numpy(), D[f"perr_{k}"].to_numpy()
        sd = rules.WITHIN_SD[k]
        lab = "not_eligible" if sd >= rules.MEAN[k] else ("reliable" if rules_v21.HALF_WIDTH[k] <= sd else "caution")
        hw = rules_v21.HALF_WIDTH[k]
        cov = np.abs(e) <= hw
        lo, hi = wilson(int(cov.sum()), len(cov))
        lopo = np.zeros(len(e), bool); lhw = []
        for s in np.unique(subj):
            o, i = subj != s, subj == s
            h = np.quantile(np.abs(e[o]), level(o.sum())); lhw.append(h)
            lopo[i] = np.abs(e[i]) <= h
        c1 = "" if k not in ("TST", "SE") else ("pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < sd else "FAIL")
        c4 = f"{np.mean(np.abs(e) <= sd):.0%}" if lab == "reliable" else ""
        L.append(f"{k:6s}  {pe.mean():+6.1f} / {pe.std(ddof=1):5.1f}   {e.mean():+6.1f} / {e.std(ddof=1):5.1f}   {c1:4s}  "
                 f"{hw:7.1f}    {cov.mean():5.0%} [{lo:.0%}, {hi:.0%}]  {'pass' if 0.80 <= cov.mean() <= 0.95 else 'FAIL':4s}  "
                 f"{np.mean(lhw):6.1f}   {lopo.mean():5.0%}    {c4}  ({lab})")
    thr = rules_v21.HARD_NIGHT_ENTROPY
    fl = D.entropy > thr
    L += ["", "## Hard-night indicator (frozen threshold %.4f)" % thr,
          f"flagged {fl.sum()}/153 (pilot window: {(D.entropy_pilot > thr).sum()}/153); "
          f"TST |error| flagged {D.err_TST[fl].abs().mean():.1f} vs other {D.err_TST[~fl].abs().mean():.1f} min; "
          f"REM |error| {D.err_REM[fl].abs().mean():.1f} vs {D.err_REM[~fl].abs().mean():.1f}",
          "", "Worst 5 nights by |TST error| (product window):"]
    for _, r in D.reindex(D.err_TST.abs().sort_values(ascending=False).index).head(5).iterrows():
        L.append(f"  {r.file}  TST err {r.err_TST:+.0f} min, window {r.win_min:.0f} min (expert {r.expert_win_min:.0f}), "
                 f"end shift {r.end_shift_min:+.0f} min, quality {'ok' if r.passed else 'FAIL'}")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_baseline.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    {"features": features, "stage": stage, "evaluate": evaluate}[sys.argv[1]]()
