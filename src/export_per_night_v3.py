"""Per-night expert values, estimates and half-widths for the proportional-bias analysis (Esma), v3 era.

Replaces results/per_night_v2.csv (its Sleep-EDF rows used the leaky pilot window, protokol_v3.md S1,
and two DOD-H nights were misaligned, dodo_plan.md Ek 1).
  variant 'v3'    product v3: whole-night window finder, v2 stager, no correction; half-width rules_v3
  variant 'v2.1'  same stager with the frozen v2.1 window finder; half-width rules_v21
Sleep-EDF: out-of-fold (subject-wise) product pipeline, results/v3_window.txt. UCDDB, DOD-H: models trained on
Sleep-EDF only (exploratory, seen before). DOD-H truth in signal coordinates (dod_run.aligned_hypnograms).
DOD-O ('dodo') rows are added only once its scored run exists (results/dodo/C3_M2_EOG1mEOG2/score.txt).
Truth = reference stages in the same window, unscored epochs dropped; estimate = soft value (SOL: first sleep).
Output: results/per_night_v3.csv. Run: .venv\\Scripts\\python.exe -I src/export_per_night_v3.py
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import rules_v21, rules_v3  # noqa: E402
from sleeprc.metrics import NAMES, change_estimate, hard  # noqa: E402
from v3_baseline import load_full  # noqa: E402
import dod_run as d  # noqa: E402

HW = {"v3": rules_v3.HALF_WIDTH, "v2.1": rules_v21.HALF_WIDTH}
rows = []


def add(dataset, person, night, variant, est, yw):
    t = hard(yw[yw >= 0])
    for k in NAMES:
        rows.append(dict(dataset=dataset, person=person, night=night, variant=variant, metric=k,
                         expert=round(float(t[k]), 2), estimate=round(float(est[k]), 2),
                         error=round(float(est[k] - t[k]), 2), half_width=HW[variant][k]))


V3 = ROOT / "data/v3"
R = pickle.loads((V3 / "window_staged.pkl").read_bytes())
base = pickle.loads((V3 / "baseline_staged.pkl").read_bytes())
full = {(f["subject"], f["night"]): f for f in load_full()}
ext_old = {(n["dataset"], n["record"]): n for n in pickle.loads((ROOT / "data/external_nights.pkl").read_bytes())}
ext = {(e["dataset"], e["record"]): e for e in (pickle.loads(p.read_bytes()) for p in sorted((V3 / "ext_full").glob("*.pkl")))}
d.configure("dodh")

for key, r in sorted(R.items(), key=lambda t: str(t[0])):
    ds = key[0]
    if ds == "sleepedf":
        y = full[key[1:]]["y"]
        add(ds, key[1], key[2], "v3", change_estimate((r["P_norm"] + r["P_yasa"]) / 2), y[r["a"]:r["b"]])
        o = base[key[1:]]
        add(ds, key[1], key[2], "v2.1", change_estimate((o["P_norm"] + o["P_yasa"]) / 2), y[o["a"]:o["b"]])
        continue
    rid = key[1]
    if ds == "dod":
        cons = d.consensus(d.aligned_hypnograms(rid))  # signal coordinates
        y = np.full(len(ext[key]["X"]), -1); m = min(len(y), len(cons)); y[:m] = cons[:m]
    else:
        y = ext[key]["y"]
    add(ds, rid, 1, "v3", change_estimate((r["P_norm"] + r["P_yasa"]) / 2), y[r["a"]:r["b"]])
    n = ext_old[key]
    a = ext[key]["a0"]
    add(ds, rid, 1, "v2.1", change_estimate(n["P_v2"]), y[a:a + len(n["y"])])

scored = ROOT / "results/dodo/C3_M2_EOG1mEOG2"
if (scored / "score.txt").exists():
    d.configure("dodo")
    for f in sorted(scored.glob("*_v3.json")) + sorted(scored.glob("*_v2.1.json")):
        rep = json.loads(f.read_text())
        if rep["metrics"] is None:
            continue
        rid, variant = f.stem.rsplit("_", 1)
        cons = d.consensus(d.aligned_hypnograms(rid))
        a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
        add("dodo", rid, 1, variant, {k: rep["metrics"][k]["value"] for k in NAMES}, cons[a:b])

D = pd.DataFrame(rows)
D.to_csv(ROOT / "results/per_night_v3.csv", index=False)
print(D.groupby(["dataset", "variant"]).person.nunique().unstack())
print(D[D.metric.isin(["TST", "SE"])].groupby(["dataset", "variant", "metric"]).error.agg(["mean", "std"]).round(1))
