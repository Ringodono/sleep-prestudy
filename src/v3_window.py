"""v3 step 3a: the window-end rule (docs/rules/protokol_v3.md; baseline in results/v3_baseline.txt).

Candidates (14), all label-free at use time:
  finder  'win'   v1 LightGBM trained on the pilot windows (frozen method)
          'full'  same settings, trained on every scored epoch of the whole recordings (incl. daytime wake)
  rule    'last'  end = last predicted sleep epoch after lights-off + 30 min (frozen product rule)
          'main G' predicted sleep bouts separated by <= G min of predicted wake are merged; the merged
                  period with the most sleep is the main sleep period; end = its last sleep epoch + 30 min
                  (G in 30, 60, 90, 120, 180, 240)
Selection (fixed before any result): mean |window end - (expert's last sleep + 30 min)| on inner
out-of-fold predictions of the training people only (5 subject-wise inner folds). It targets the error
source found in the baseline and needs no staging. The window START is unchanged (lights-off).
Measurement: outer = the pilot's 10 subject-wise folds; test nights go through the full v2 pipeline
(norm model of that fold + YASA, both on the chosen window). Same truth and criteria as v3_baseline.
External sets (UCDDB, DOD-H; already seen, exploratory): rule chosen by the same inner selection over all
78 Sleep-EDF people, finders trained on all of Sleep-EDF, v2 as frozen; compared with the old windows.

  .venv\\Scripts\\python.exe -I -u src/v3_window.py external   # whole-recording features of UCDDB, DOD-H
  .venv\\Scripts\\python.exe -I -u src/v3_window.py select     # nested selection, windows
  .venv\\Scripts\\python.exe -I -u src/v3_window.py stage      # v2 + YASA on the new windows
  .venv\\Scripts\\python.exe -I -u src/v3_window.py evaluate   # -> results/v3_window.txt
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
from v3_baseline import CH, EDF, PARAMS, level, load_full, pilot_folds  # noqa: E402

V3 = ROOT / "data/v3"
EXT = V3 / "ext_full"
GAPS = (30, 60, 90, 120, 180, 240)
CANDIDATES = [(f, "last", 0) for f in ("win", "full")] + [(f, "main", g) for f in ("win", "full") for g in GAPS]
TRAIL = 60  # 30 min, as rules.TRAILING_WAKE_EPOCHS


def name(c):
    return f"{c[0]}/{c[1]}" + (f" {c[2]}" if c[1] == "main" else "")


def window_end(P1, a0, cand):
    """End epoch of the analysis window from whole-recording probabilities (label-free)."""
    s = P1[a0:].argmax(1) > 0
    idx = np.flatnonzero(s)
    if len(idx) == 0:
        return len(P1)
    if cand[1] == "last":
        last = idx[-1]
    else:
        breaks = np.flatnonzero(np.diff(idx) - 1 > cand[2] * 2)  # wake run longer than G min
        starts, ends = np.r_[0, breaks + 1], np.r_[breaks, len(idx) - 1]
        best = max(range(len(starts)), key=lambda i: ends[i] - starts[i])  # most sleep epochs
        last = idx[ends[best]]
    return int(min(a0 + last + 1 + TRAIL, len(P1)))


def expert_end(y):
    s = np.flatnonzero(y > 0)
    return int(min(s[-1] + 61, len(y))) if len(s) else len(y)


def fit(X, y):
    import lightgbm as lgb
    return lgb.LGBMClassifier(**PARAMS).fit(X, y)


def train_finders(cas_tr, full_tr):
    """'win': pilot windows (cached features); 'full': all scored epochs of the whole recordings."""
    Xw = np.vstack([c["X"][c["y"] >= 0] for c in cas_tr]); yw = np.concatenate([c["y"][c["y"] >= 0] for c in cas_tr])
    Xf = np.vstack([f["X"][f["y"] >= 0] for f in full_tr]); yf = np.concatenate([f["y"][f["y"] >= 0] for f in full_tr])
    return {"win": fit(Xw, yw), "full": fit(Xf, yf)}


def choose(cas, full, subjects, seed=0):
    """Inner selection on the given people: 5 subject-wise folds, mean |end error| per candidate."""
    from sklearn.model_selection import GroupKFold
    ids = [i for i, c in enumerate(cas) if c["subject"] in subjects]
    g = np.array([cas[i]["subject"] for i in ids])
    err = {c: [] for c in CANDIDATES}
    for tr, te in GroupKFold(5).split(ids, groups=g):
        models = train_finders([cas[ids[i]] for i in tr], [full[ids[i]] for i in tr])
        for i in te:
            f = full[ids[i]]
            P = {k: m.predict_proba(f["X"]) for k, m in models.items()}
            ee = expert_end(f["y"])
            for c in CANDIDATES:
                err[c].append(abs(window_end(P[c[0]], f["a0"], c) - ee) / 2)
    score = {c: float(np.mean(v)) for c, v in err.items()}
    return min(score, key=score.get), score


# ---------------------------------------------------------------- external whole-recording features
def ext_job(job):
    import warnings
    warnings.filterwarnings("ignore")
    from sleeprc.edf import load_recording
    from sleeprc.features import channel_features
    from sleeprc.quality import rescale_to_reference
    dataset, rid, path, meta = job
    out = EXT / f"{dataset}_{rid}.pkl"
    if out.exists():
        return rid, "cached"
    if dataset == "ucddb":
        import ucddb_run as u
        ch = ("C3A2", "Lefteye-RightEye")
        rec = rescale_to_reference(load_recording(path, ch), ch)
        y = np.array([u.CODE.get(int(s), -1) for s in np.loadtxt(u.UCD / f"{rid}_stage.txt", dtype=int)])
        a0 = 0  # recordings start at lights-out (frozen UCDDB plan)
    else:
        import dod_run as d
        ch = ("C3_M2", "EOG1-EOG2")
        rec = d.load(path, *ch)
        hyps = d.scorer_hypnograms(rid)
        y, a0 = d.consensus(hyps), d.lights_off_index(hyps)  # lights-off = DOD convention (frozen DOD plan)
    n = rec.n_epochs(ch[0])
    X = np.hstack([channel_features(*rec.signals[c], n) for c in ch]).astype(np.float32)
    yy = np.full(n, -1); m = min(n, len(y)); yy[:m] = y[:m]
    out.write_bytes(pickle.dumps(dict(dataset=dataset, record=rid, path=str(path), ch=ch, X=X, y=yy, a0=int(a0), **meta)))
    return rid, f"{n} epochs"


def external():
    sys.path.insert(0, str(ROOT / "src"))
    EXT.mkdir(parents=True, exist_ok=True)
    det = pd.read_excel(ROOT / "data/raw/ucddb/SubjectDetails.xls")
    jobs = []
    for p in sorted((ROOT / "data/raw/ucddb").glob("ucddb*.rec")):
        r = det[det["Study Number"].str.lower() == p.stem].iloc[0]
        jobs.append(("ucddb", p.stem, p, dict(age=int(r.Age), male=r.Gender == "M")))
    for p in sorted((ROOT / "data/raw/dod/dodh").glob("*.h5")):
        if not p.name.startswith("._"):
            jobs.append(("dod", p.stem, p, dict(age=None, male=None)))
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (rid, status) in enumerate(pool.map(ext_job, jobs), 1):
            print(f"{i}/{len(jobs)} {rid} {status}", flush=True)


def load_ext():
    return [pickle.loads(p.read_bytes()) for p in sorted(EXT.glob("*.pkl"))]


# ---------------------------------------------------------------- select
def select():
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    fl = {(d["subject"], d["night"]): d for d in load_full()}
    full = [fl[(c["subject"], c["night"])] for c in cas]
    fold = pilot_folds(cas)
    out = dict(sleepedf={}, choice={}, scores={})
    for k in range(10):
        train_s = {s for s, f in fold.items() if f != k}
        best, score = choose(cas, full, train_s)
        out["choice"][k], out["scores"][k] = best, score
        tr = [i for i, c in enumerate(cas) if c["subject"] in train_s]
        models = train_finders([cas[i] for i in tr], [full[i] for i in tr])
        for i, c in enumerate(cas):
            if fold[c["subject"]] == k:
                f = full[i]
                P = models[best[0]].predict_proba(f["X"])
                out["sleepedf"][(c["subject"], c["night"])] = dict(fold=k, cand=best, a=f["a0"], b=window_end(P, f["a0"], best))
        print(f"outer fold {k}: chose {name(best)} (inner mean |end error| {score[best]:.1f} min; "
              f"frozen win/last {score[('win', 'last', 0)]:.1f})", flush=True)
    best, score = choose(cas, full, set(fold))
    out["final"], out["final_scores"] = best, score
    models = train_finders(cas, full)
    out["external"] = {}
    for e in load_ext():
        P = models[best[0]].predict_proba(e["X"])
        out["external"][(e["dataset"], e["record"])] = dict(a=e["a0"], b=window_end(P, e["a0"], best))
    print(f"final rule (all 78 people): {name(best)}; inner scores: " +
          ", ".join(f"{name(c)} {v:.1f}" for c, v in sorted(score.items(), key=lambda t: t[1])), flush=True)
    (V3 / "window_select.pkl").write_bytes(pickle.dumps(out))


# ---------------------------------------------------------------- stage
def yasa_job(args):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    key, path, ch, a, b, age, male, rescale = args
    from sleeprc.edf import Recording, load_recording
    from sleeprc.quality import check, rescale_to_reference
    from sleeprc.stager import YasaStager
    if str(path).endswith(".h5"):
        import dod_run as d
        rec = d.load(path, *ch)
    else:
        rec = load_recording(path, ch)
        if rescale:
            rec = rescale_to_reference(rec, ch)
    cropped = {}
    for c in ch:
        x, fs = rec.signals[c]
        step = int(round(30 * fs))
        cropped[c] = (x[a * step:b * step], fs)
    P = YasaStager(*ch, age=age, male=male).predict_proba(Recording(rec.path, rec.start, cropped))
    return key, P, bool(check(rec, ch, a, b)["passed"])


def stage():
    import lightgbm as lgb
    from sleeprc.stager import MODELS, night_norm
    cas = pickle.loads((ROOT / "data/nights_cassette.pkl").read_bytes())
    fl = {(d["subject"], d["night"]): d for d in load_full()}
    W = pickle.loads((V3 / "window_select.pkl").read_bytes())
    base = pickle.loads((V3 / "baseline_staged.pkl").read_bytes())
    fold = pilot_folds(cas)
    res, jobs = {}, []
    for k in range(10):
        tr = [c for c in cas if fold[c["subject"]] != k]
        m = [c["y"] >= 0 for c in tr]
        nm = fit(np.vstack([night_norm(c["X"])[mm] for c, mm in zip(tr, m)]), np.concatenate([c["y"][mm] for c, mm in zip(tr, m)]))
        for c in cas:
            if fold[c["subject"]] != k:
                continue
            key = ("sleepedf", c["subject"], c["night"])
            w, f, o = W["sleepedf"][key[1:]], fl[key[1:]], base[key[1:]]
            res[key] = dict(a=w["a"], b=w["b"], P_norm=nm.predict_proba(night_norm(f["X"][w["a"]:w["b"]])), y=f["y"])
            if (o["a"], o["b"]) == (w["a"], w["b"]):
                res[key].update(P_yasa=o["P_yasa"], passed=o["quality"]["passed"])
            else:
                jobs.append((key, EDF / "sleep-cassette" / f["file"], CH, w["a"], w["b"], f["age"], f["male"], False))
    nm_all = lgb.Booster(model_file=str(MODELS / "lgbm_eeg_eog_norm_v2.txt"))
    for e in load_ext():
        key = (e["dataset"], e["record"])
        w = W["external"][key]
        res[key] = dict(a=w["a"], b=w["b"], P_norm=nm_all.predict(night_norm(e["X"][w["a"]:w["b"]])), y=e["y"])
        jobs.append((key, e["path"], e["ch"], w["a"], w["b"], e["age"], e["male"], e["dataset"] == "ucddb"))
    print(f"YASA runs needed: {len(jobs)}", flush=True)
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (key, P, ok) in enumerate(pool.map(yasa_job, jobs), 1):
            res[key].update(P_yasa=P, passed=ok)
            if i % 10 == 0 or i == len(jobs):
                print(f"YASA {i}/{len(jobs)}", flush=True)
    (V3 / "window_staged.pkl").write_bytes(pickle.dumps(res))


# ---------------------------------------------------------------- evaluate
def night_row(P, y_window, extra):
    yw = y_window
    e, t = change_estimate(P), hard(yw[yw >= 0])
    r = dict(extra, entropy=summaries(P)["entropy"])
    for k in NAMES:
        r[f"err_{k}"] = e[k] - t[k]
    return r


def criteria(D, hw_src=None):
    """Lines with bias/SD, C1, frozen-hw coverage, conformal hw (LOPO on Sleep-EDF or from hw_src)."""
    from stager_trial import wilson
    lines, hws = [], {}
    subj = D.person.to_numpy()
    for k in NAMES:
        e = D[f"err_{k}"].to_numpy()
        sd = rules.WITHIN_SD[k]
        cov = np.abs(e) <= rules_v21.HALF_WIDTH[k]
        lo, hi = wilson(int(cov.sum()), len(cov))
        if hw_src is None:
            lc = np.zeros(len(e), bool); hs = []
            for s in np.unique(subj):
                o, i = subj != s, subj == s
                h = np.quantile(np.abs(e[o]), level(o.sum())); hs.append(h); lc[i] = np.abs(e[i]) <= h
            hws[k] = float(np.quantile(np.abs(e), level(len(e))))
            conf = f"LOPO hw {np.mean(hs):6.1f} cov {lc.mean():4.0%}"
        else:
            conf = f"SEDF hw {hw_src[k]:6.1f} cov {np.mean(np.abs(e) <= hw_src[k]):4.0%}"
        c1 = "" if k not in ("TST", "SE") else ("pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < sd else "FAIL")
        c4 = f"C4 {np.mean(np.abs(e) <= sd):.0%}" if k in ("TST", "SE") else ""
        lines.append(f"  {k:5s} bias {e.mean():+6.1f}  SD {e.std(ddof=1):6.1f}  MAE {np.abs(e).mean():6.1f}  {c1:4s}  "
                     f"frozen-hw cov {cov.mean():4.0%} [{lo:.0%},{hi:.0%}]  {conf}  {c4}")
    return lines, hws


def evaluate():
    W = pickle.loads((V3 / "window_select.pkl").read_bytes())
    R = pickle.loads((V3 / "window_staged.pkl").read_bytes())
    base = pickle.loads((V3 / "baseline_staged.pkl").read_bytes())
    ext_old = {(n["dataset"], n["record"]): n for n in pickle.loads((ROOT / "data/external_nights.pkl").read_bytes())}
    ext = {(e["dataset"], e["record"]): e for e in load_ext()}
    rows = []
    for key, r in R.items():
        ds = key[0]
        y = r["y"]
        P = (r["P_norm"] + r["P_yasa"]) / 2
        ee = expert_end(y)
        rows.append(night_row(P, y[r["a"]:r["b"]], dict(dataset=ds, variant="new", person=key[1], night=key[-1],
                                                         passed=r["passed"], end_err=(r["b"] - ee) / 2, win=(r["b"] - r["a"]) / 2)))
        if ds == "sleepedf":
            o = base[key[1:]]
            rows.append(night_row((o["P_norm"] + o["P_yasa"]) / 2, y[o["a"]:o["b"]],
                                  dict(dataset=ds, variant="old", person=key[1], night=key[2], passed=o["quality"]["passed"],
                                       end_err=(o["b"] - ee) / 2, win=(o["b"] - o["a"]) / 2)))
        else:
            n = ext_old[key]
            a0 = ext[key]["a0"]
            b_old = a0 + len(n["y"])
            rows.append(night_row(n["P_v2"], n["y"], dict(dataset=ds, variant="old", person=key[1], night=1, passed=True,
                                                          end_err=(b_old - ee) / 2, win=len(n["y"]) / 2)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "results/v3_window_nights.csv", index=False)
    L = ["v3 step 3a: window-end rule (docs/rules/protokol_v3.md). old = frozen rule (win/last); new = nested selection.",
         "Sleep-EDF: outer 10 subject-wise folds, rule chosen in inner folds of the training people only.",
         "UCDDB, DOD-H: exploratory (already seen); rule chosen on all of Sleep-EDF; v2 models as frozen.", "",
         "Rule chosen per outer fold: " + ", ".join(f"{k}:{name(c)}" for k, c in W["choice"].items()),
         "Final rule (all 78 people): " + name(W["final"]),
         "Inner scores, all people (mean |end error|, min): " +
         ", ".join(f"{name(c)} {v:.1f}" for c, v in sorted(W["final_scores"].items(), key=lambda t: t[1])), ""]
    hw_new = None
    for ds in ("sleepedf", "ucddb", "dod"):
        for variant in ("old", "new"):
            d = D[(D.dataset == ds) & (D.variant == variant)]
            L.append(f"## {ds} / {variant}: {len(d)} nights, quality passed {int(d.passed.sum())}; "
                     f"window end - expert end: median {d.end_err.median():+.0f} min, mean |.| {d.end_err.abs().mean():.0f} min, "
                     f"> 60 min off on {int((d.end_err.abs() > 60).sum())}, > 180 on {int((d.end_err.abs() > 180).sum())}; "
                     f"too early by > 30 min on {int((d.end_err < -30).sum())}")
            if ds == "sleepedf":
                lines, hws = criteria(d)
                if variant == "new":
                    hw_new = hws
            else:
                lines, _ = criteria(d, hw_src=hw_new if variant == "new" else rules_v21.HALF_WIDTH)
            L += lines
            if ds == "sleepedf" and variant == "new":
                thr = rules_v21.HARD_NIGHT_ENTROPY
                fl = d.entropy > thr
                L.append(f"  hard night (frozen thr): flagged {fl.sum()}; TST |err| {d.err_TST[fl].abs().mean():.1f} vs "
                         f"{d.err_TST[~fl].abs().mean():.1f} min")
                L.append("  conformal 90% half-widths of the new rule on Sleep-EDF (all nights): " +
                         ", ".join(f"{k} {v:.1f}" for k, v in hw_new.items()))
            L.append("")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_window.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    {"external": external, "select": select, "stage": stage, "evaluate": evaluate}[sys.argv[1]]()
