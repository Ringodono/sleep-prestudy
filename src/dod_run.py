"""Second external test: DOD-H (Dreem Open Datasets, 25 healthy adults, five scorers per night).

  blind   run v1 and v2 on every DOD-H night; reads from the scorer files only the index of the
          first epoch scored by all five scorers (lights-off, the DOD convention), never the stages.
  score   (needs the signed plan docs/test_plan/dod_plan.md) C1, C3, C4 against the five-scorer
          consensus, plus the human benchmark: each scorer against the consensus of the other four,
          so the model's error can be compared with how much expert scorers disagree.

Consensus: majority vote, ties broken by the scorer who agrees best with the others (soft agreement),
as in Guillot et al. (2020), github.com/Dreem-Organization/dreem-learning-evaluation (MIT).
The files label signals as mV, but the amplitudes are µV (typical epoch SD about 20, not 0.02):
values are used as µV, and the quality gate's unit check guards this. DOD files carry no age or sex, so v2 runs without them.
Usage: .venv/bin/python src/dod_run.py blind --eeg C3_M2 --eog EOG1-EOG2
"""
import argparse
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.edf import Recording  # noqa: E402
from sleeprc.metrics import NAMES, hard  # noqa: E402
from sleeprc.report import Profile, night  # noqa: E402
from sleeprc.stager import LightGBMStager, V2Stager  # noqa: E402

DOD = ROOT / "data/raw/dod"
# per set: rules evaluated (first = primary analysis, also used for the human benchmark), plan, output folder
SETS = {"dodh": dict(title="DOD-H", rules=("v1", "v2"), plan="docs/test_plan/dod_plan.md", results="results/dod"),
        "dodo": dict(title="DOD-O", rules=("v3", "v2.1"), plan="docs/test_plan/dodo_plan.md", results="results/dodo")}
SET = "dodh"
SCORERS = DOD / "dreem-learning-evaluation/scorers/dodh"
PLAN = ROOT / "docs/test_plan/dod_plan.md"


def configure(name):
    global SET, SCORERS, PLAN
    SET, SCORERS, PLAN = name, DOD / f"dreem-learning-evaluation/scorers/{name}", ROOT / SETS[name]["plan"]


def load(path, eeg, eog):
    with h5py.File(path, "r") as f:
        start = datetime.fromtimestamp(float(f.attrs["start_time"]))
        sig = {}
        for c in (eeg, eog):
            parts = c.split("-") if "-" in c else [c]
            arrs = [f[f"signals/{'eog' if p.startswith('EOG') else 'eeg'}/{p}"][:] for p in parts]
            x = arrs[0] - arrs[1] if len(arrs) == 2 else arrs[0]
            sig[c] = (x.astype(np.float32), 250.0)  # values are µV although the file attribute says mV
    return Recording(str(path), start, sig)


def scorer_hypnograms(rid):
    return {s.name: np.array(json.loads((s / f"{rid}.json").read_text())) for s in sorted(SCORERS.iterdir())}


def lights_off_index(hyps):
    return max(int(np.flatnonzero(h >= 0)[0]) for h in hyps.values())


def h5_epochs(path):
    with h5py.File(path, "r") as f:
        return f["signals/eeg/C3_M2"].shape[0] // (250 * 30)


def signal_start_blind(path, hyps):
    """Epoch (scorer coordinates) at which the h5 signal starts, from the scored/unscored pattern and the
    file length only (no stages): DOD-O files hold exactly the span scored by all five scorers
    (index_min..index_max, Dreem's convention); otherwise assume the signal starts with the scorer files.
    See docs/test_plan/dodo_plan.md, Ek 1."""
    H = list(hyps.values())
    imin = lights_off_index(hyps)
    imax = len(H[0]) - max(int(np.flatnonzero(h[::-1] >= 0)[0]) for h in H)
    return imin if h5_epochs(path) == imax - imin else 0


def signal_start_scored(path, hyps):
    """Scoring step only: offset where the h5's own hypnogram best matches the scorer consensus,
    searched over 0..len(scorer files) - h5 length."""
    with h5py.File(path, "r") as f:
        hh = np.array(f["hypnogram"][:])
    cons = consensus(hyps)
    best = (0, -1.0)
    for o in range(0, max(len(cons) - len(hh), 0) + 1):
        seg = cons[o:o + len(hh)]
        m = (hh[:len(seg)] >= 0) & (seg >= 0)
        if m.any():
            a = float((hh[:len(seg)][m] == seg[m]).mean())
            if a > best[1]:
                best = (o, a)
    return best[0]


def aligned_hypnograms(rid):
    """Scorer hypnograms in signal coordinates (epoch 0 = first epoch of the h5 signal)."""
    hyps = scorer_hypnograms(rid)
    o = signal_start_scored(DOD / SET / f"{rid}.h5", hyps)
    return {n: h[o:] for n, h in hyps.items()}


def tag(eeg, eog):
    return f"{eeg}_{eog}".replace("-", "m")


def blind(eeg, eog):
    out = ROOT / SETS[SET]["results"] / tag(eeg, eog)
    out.mkdir(parents=True, exist_ok=True)
    rows, skipped = [], []
    for path in sorted(p for p in (DOD / SET).glob("*.h5") if not p.name.startswith("._")):
        rid = path.stem
        if not (SCORERS / "scorer_1" / f"{rid}.json").exists():
            skipped.append(rid)
            continue
        rec = load(path, eeg, eog)
        hyps = scorer_hypnograms(rid)
        off_epoch = max(lights_off_index(hyps) - signal_start_blind(path, hyps), 0)  # signal coordinates
        off = rec.start + timedelta(seconds=30 * off_epoch)
        for rules in SETS[SET]["rules"]:
            make = (lambda: LightGBMStager(eeg, eog)) if rules == "v1" else (lambda: V2Stager(eeg, eog))
            t = time.perf_counter()
            rep, _ = night(rec, make(), lights_off=off, profile=Profile(rules))
            rep["seconds"] = round(time.perf_counter() - t, 2)
            (out / f"{rid}_{rules}.json").write_text(json.dumps(rep) + "\n")
            rows.append(dict(record=rid, rules=rules, quality=rep["quality"]["passed"],
                             bad=rep["quality"]["bad_epoch_fraction"], hours=rep["window"]["minutes"] / 60,
                             seconds=rep["seconds"], reasons="; ".join(rep["quality"]["reasons"])))
            print(rows[-1], flush=True)
    D = pd.DataFrame(rows)
    D.to_csv(out / "blind_summary.csv", index=False)
    print(f"\n{SETS[SET]['title']} {tag(eeg, eog)}: {D.record.nunique()} nights; quality passed " +
          ", ".join(f"{r} {int(D[D.rules == r].quality.sum())}" for r in SETS[SET]["rules"]) +
          f"; time per night median {D.seconds.median():.1f} s; skipped (no scorer files): {skipped}")


def soft_agreement(h, others):
    P = np.zeros((6, len(h)))
    for o in others:
        P[o + 1, np.arange(len(h))] += 1
    P = P / np.maximum(P.max(0), 1)
    return P[h + 1, np.arange(len(h))].mean()


def consensus(hyps):
    names = list(hyps)
    rank = sorted(names, key=lambda n: -soft_agreement(hyps[n], [hyps[m] for m in names if m != n]))
    H = np.array([hyps[n] for n in rank]) + 1
    P = np.zeros((6, H.shape[1]))
    for h in H:
        P[h, np.arange(H.shape[1])] += 1
    c = P.argmax(0)
    ties = (P == P[c, np.arange(H.shape[1])]).sum(0) > 1
    c[ties] = H[0][ties]
    return c - 1


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def window_metrics(h, a, b):
    hw = h[a:b]
    return hard(hw[hw >= 0])


def score(eeg, eog):
    if not PLAN.exists():
        sys.exit(f"refusing to score: {PLAN.relative_to(ROOT)} (signed test plan) is missing")
    folder = ROOT / SETS[SET]["results"] / tag(eeg, eog)
    primary = SETS[SET]["rules"][0]
    lines = [f"{SETS[SET]['title']} external test, channels {eeg} + {eog}; reference = five-scorer consensus; "
             f"primary analysis {primary}"]
    human, hardn = [], []
    for rules in SETS[SET]["rules"]:
        r = Profile(rules).rules
        rows = []
        for f in sorted(folder.glob(f"*_{rules}.json")):
            rid = f.stem.rsplit("_", 1)[0]
            rep = json.loads(f.read_text())
            if rep["metrics"] is None:
                rows.append(dict(record=rid, excluded=True)); continue
            hyps = aligned_hypnograms(rid)  # signal coordinates (Ek 1)
            a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
            true = window_metrics(consensus(hyps), a, b)
            row = dict(record=rid, excluded=False)
            cons = consensus(hyps)
            pred = np.array(rep["hypnogram"]); m = cons[a:a + len(pred)] >= 0
            row["acc"] = float((pred[m[:len(pred)]] == cons[a:a + len(pred)][m[:len(pred)]]).mean())
            for k in NAMES:
                mm = rep["metrics"][k]
                row[f"err_{k}"] = mm["value"] - true[k]
                row[f"cov_{k}"] = mm["range90"][0] <= true[k] <= mm["range90"][1]
                row[f"lab_{k}"] = mm["label"]
            rows.append(row)
            if rules == primary and rep.get("night_difficulty"):  # hard-night indicator (descriptive)
                S = np.array([h[a:b] for h in hyps.values()])
                ok = (S >= 0).all(0)
                Q = np.zeros((ok.sum(), 5))
                for s in S[:, ok]:
                    Q[np.arange(ok.sum()), s] += 1
                Q /= S.shape[0]
                tst = [hard(s[s >= 0])["TST"] for s in S]
                hardn.append(dict(flag=rep["night_difficulty"]["hard_night"], tst=abs(row["err_TST"]), rem=abs(row["err_REM"]),
                                  exp_ent=float((-(Q * np.log(Q + 1e-12)).sum(1)).mean()), exp_tst_sd=float(np.std(tst, ddof=1))))
            if rules == primary:  # human benchmark on the same windows
                for s in hyps:
                    rest = {n: h for n, h in hyps.items() if n != s}
                    cs = consensus(rest)
                    ms, mc = window_metrics(hyps[s], a, b), window_metrics(cs, a, b)
                    ok = (cs[a:b] >= 0) & (hyps[s][a:b] >= 0)
                    human.append(dict(record=rid, scorer=s, acc=float((hyps[s][a:b][ok] == cs[a:b][ok]).mean()),
                                      **{f"err_{k}": ms[k] - mc[k] for k in NAMES}))
        D = pd.DataFrame(rows); U = D[~D.excluded]
        lines += ["", f"## {rules} ({r.RULES_VERSION}): {len(U)} nights scored, {int(D.excluded.sum())} withheld; "
                      f"epoch agreement with consensus {U.acc.mean():.3f}",
                  "metric  bias    errSD  withinSD  C1     coverage  95% CI       C3 (80-95%)  C4 (>=85% within SD, reliable only)"]
        for k in NAMES:
            e = U[f"err_{k}"].astype(float); cov = U[f"cov_{k}"].astype(bool)
            lo, hi = wilson(int(cov.sum()), len(cov))
            c1 = ""
            if k in ("TST", "SE"):
                c1 = "pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < r.WITHIN_SD[k] else "FAIL"
            c4 = ""
            if (U[f"lab_{k}"] == "reliable").all():
                w = np.mean(np.abs(e) <= r.WITHIN_SD[k]); c4 = f"{w:.0%} {'pass' if w >= 0.85 else 'FAIL'}"
            lines.append(f"{k:6s}  {e.mean():+6.1f}  {e.std(ddof=1):6.1f}  {r.WITHIN_SD[k]:6.1f}    {c1:5s}  {cov.mean():5.0%}     "
                         f"[{lo:.0%}, {hi:.0%}]  {'pass' if 0.80 <= cov.mean() <= 0.95 else 'FAIL':11s}  {c4}")
    Hm = pd.DataFrame(human)
    lines += ["", f"## Human benchmark: each scorer vs consensus of the other four ({len(Hm)} scorer-nights)",
              f"epoch agreement {Hm.acc.mean():.3f} (per scorer: " + ", ".join(f"{s} {g.acc.mean():.3f}" for s, g in Hm.groupby('scorer')) + ")",
              "metric  bias    errSD   (compare with the model's errSD above)"]
    for k in NAMES:
        e = Hm[f"err_{k}"]
        lines.append(f"{k:6s}  {e.mean():+6.1f}  {e.std(ddof=1):6.1f}")
    if hardn:
        from scipy.stats import mannwhitneyu
        Hn = pd.DataFrame(hardn); f, o = Hn[Hn.flag], Hn[~Hn.flag]
        p = lambda c: mannwhitneyu(f[c], o[c]).pvalue if len(f) and len(o) else float("nan")
        lines += ["", f"## Hard-night indicator ({primary}, descriptive): flagged {len(f)}/{len(Hn)}",
                  f"TST |error| flagged {f.tst.mean():.1f} vs other {o.tst.mean():.1f} min (p = {p('tst'):.3f}); "
                  f"REM |error| {f.rem.mean():.1f} vs {o.rem.mean():.1f} (p = {p('rem'):.3f})",
                  f"expert entropy {f.exp_ent.mean():.2f} vs {o.exp_ent.mean():.2f} (p = {p('exp_ent'):.3f}); "
                  f"TST SD between the five scorers {f.exp_tst_sd.mean():.1f} vs {o.exp_tst_sd.mean():.1f} min (p = {p('exp_tst_sd'):.3f})"]
    (folder / "score.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["blind", "score"])
    ap.add_argument("--eeg", required=True)
    ap.add_argument("--eog", required=True)
    ap.add_argument("--set", choices=list(SETS), default="dodh")
    a = ap.parse_args()
    configure(a.set)
    (blind if a.step == "blind" else score)(a.eeg, a.eog)
