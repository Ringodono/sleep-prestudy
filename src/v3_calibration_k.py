"""How many locally scored nights does site calibration need? (exploratory; all sets already seen)

Frozen procedure (sleeprc/site.py, site-cal-2026-12-08): offset = mean(estimate - expert) over k local nights;
half-width = v3 half-width * sqrt(1 + 1/k); labels by the frozen rule. Evaluated for k = 3, 5, 10, 15, 20 with
1000 random person-wise splits (k people calibrate, the rest are scored), on the v3 estimates of:
  dodo       DOD-O, 55 nights (results/per_night_v3.csv)
  telemetry  Sleep-EDF telemetry, 22 people x 2 nights (results/v3_telemetry_nights.csv)
  ucddb      UCDDB, 25 nights;  dod  DOD-H, 25 nights (results/per_night_v3.csv)
Reported per k: share of splits passing C1 (TST, SE), C3 (80-95%) and C4 (>= 85% within SD) on the scored nights,
and the mean |offset error| (how far the k-night offset is from the full-set offset).
Run: .venv\\Scripts\\python.exe -I src/v3_calibration_k.py   -> results/v3_calibration_k.txt
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc import rules_v3 as R  # noqa: E402
from sleeprc import site  # noqa: E402
from sleeprc.metrics import NAMES  # noqa: E402

KS, SPLITS, SEED = (3, 5, 10, 15, 20), 1000, 0


def load():
    P = pd.read_csv(ROOT / "results/per_night_v3.csv")
    P = P[P.variant == "v3"]
    sets = {}
    for ds in ("dodo", "ucddb", "dod"):
        d = P[P.dataset == ds]
        est = d.pivot_table(index=["person", "night"], columns="metric", values="estimate")
        tru = d.pivot_table(index=["person", "night"], columns="metric", values="expert")
        sets[ds] = [(p, est.loc[(p, n)].to_dict(), tru.loc[(p, n)].to_dict()) for p, n in est.index]
    T = pd.read_csv(ROOT / "results/v3_telemetry_nights.csv")
    sets["telemetry"] = [(r.subject, {k: getattr(r, f"est_{k}") for k in NAMES}, {k: getattr(r, f"true_{k}") for k in NAMES})
                         for r in T.itertuples()]
    return sets


def evaluate(nights, k, rng):
    persons = np.array(sorted({n[0] for n in nights}, key=str), dtype=object)
    full_off = {m: np.mean([e[m] - t[m] for _, e, t in nights]) for m in NAMES}
    res = {m: dict(c1=[], c3=[], c4=[], off=[]) for m in ("TST", "SE")}
    for _ in range(SPLITS):
        cal = set(rng.choice(persons, k, replace=False))
        C = [n for n in nights if n[0] in cal]
        Tn = [n for n in nights if n[0] not in cal]
        s = site.fit([e for _, e, _ in C], [t for _, _, t in C])
        rows = [(site.apply(e, s, R), t) for _, e, t in Tn]
        for m in ("TST", "SE"):
            e = np.array([r[m][0] - t[m] for r, t in rows])
            cov = np.mean([r[m][1] <= t[m] <= r[m][2] for r, t in rows])
            res[m]["c1"].append(abs(e.mean()) <= dict(TST=10, SE=2)[m] and e.std(ddof=1) < R.WITHIN_SD[m])
            res[m]["c3"].append(0.80 <= cov <= 0.95)
            res[m]["c4"].append(np.mean(np.abs(e) <= R.WITHIN_SD[m]) >= 0.85)
            res[m]["off"].append(abs(s["offset"][m] - full_off[m]))
    return res, full_off


def main():
    sets = load()
    rng = np.random.default_rng(SEED)
    L = ["Site calibration: how many local nights? (exploratory; v3 estimates; person-wise splits, "
         f"{SPLITS} per k)", "Cells: share of splits passing C1 / C3 / C4 on the scored nights; |offset error| = distance of the",
         "k-night offset from the full-set offset (TST min, SE points).", ""]
    for ds in ("dodo", "telemetry", "ucddb", "dod"):
        nights = sets[ds]
        n_p = len({n[0] for n in nights})
        full_off = {m: np.mean([e[m] - t[m] for _, e, t in nights]) for m in NAMES}
        L.append(f"## {ds}: {len(nights)} nights, {n_p} people; uncalibrated bias TST {full_off['TST']:+.1f} min, SE {full_off['SE']:+.1f}")
        L.append("k     TST C1   C3    C4   |off err|    SE C1   C3    C4   |off err|")
        for k in KS:
            if n_p - k < 10:
                continue
            res, _ = evaluate(nights, k, rng)
            f = lambda m, c: f"{np.mean(res[m][c]):4.0%}"
            L.append(f"{k:<4d}  {f('TST', 'c1')}  {f('TST', 'c3')}  {f('TST', 'c4')}   {np.mean(res['TST']['off']):5.1f}      "
                     f"{f('SE', 'c1')}  {f('SE', 'c3')}  {f('SE', 'c4')}   {np.mean(res['SE']['off']):5.2f}")
        L.append("")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_calibration_k.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
