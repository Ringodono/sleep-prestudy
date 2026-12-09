"""Evaluate site calibration (sleeprc/site.py) on an external set from the saved blind reports.

Repeated random splits: k nights calibrate, the remaining nights are scored with the frozen
criteria (C1 bias and SD vs within-person SD, C3 coverage 80-95%, C4 >= 85% within SD for
"reliable" metrics). Reported: the mean over splits and the share of splits that pass.
Usage: .venv/bin/python src/site_calibration.py ucddb   (exploratory: UCDDB was already scored)
       .venv/bin/python src/site_calibration.py dod     (clean: frozen before DOD-H scoring)
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import site  # noqa: E402
from sleeprc.metrics import NAMES, hard  # noqa: E402
from sleeprc.report import Profile  # noqa: E402

SPLITS, SEED = 500, 0


def nights_ucddb(rules):
    import ucddb_run as u
    folder = ROOT / "results/ucddb/C3A2_LefteyemRightEye_rescaled"
    out = []
    for f in sorted(folder.glob(f"*_{rules}.json")):
        rep = json.loads(f.read_text())
        st = np.loadtxt(u.UCD / f"{f.stem.rsplit('_', 1)[0]}_stage.txt", dtype=int)
        y = np.array([u.CODE.get(int(s), -1) for s in st])
        a, b = rep["window"]["start_epoch"], min(rep["window"]["end_epoch"], len(y))
        yw = y[a:b]
        out.append(({m: rep["metrics"][m]["value"] for m in NAMES}, hard(yw[yw >= 0])))
    return out


def nights_dod(rules, which="dod"):
    import dod_run as d
    d.configure("dodo" if which == "dodo" else "dodh")
    folder = ROOT / d.SETS[d.SET]["results"] / "C3_M2_EOG1mEOG2"
    if not d.PLAN.exists():
        sys.exit(f"{d.PLAN} missing")
    out = []
    for f in sorted(folder.glob(f"*_{rules}.json")):
        rep = json.loads(f.read_text())
        if rep["metrics"] is None:
            continue
        rid = f.stem.rsplit("_", 1)[0]
        a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
        out.append(({m: rep["metrics"][m]["value"] for m in NAMES}, d.window_metrics(d.consensus(d.aligned_hypnograms(rid)), a, b)))
    return out


def evaluate(nights, rules_mod, k):
    rng = np.random.default_rng(SEED)
    n = len(nights)
    res = {m: dict(bias=[], sd=[], cov=[], c1=[], c3=[], c4=[]) for m in NAMES}
    for _ in range(SPLITS):
        idx = rng.permutation(n)
        cal, test = idx[:k], idx[k:]
        s = site.fit([nights[i][0] for i in cal], [nights[i][1] for i in cal])
        rows = [(site.apply(nights[i][0], s, rules_mod), nights[i][1]) for i in test]
        for m in NAMES:
            e = np.array([r[m][0] - t[m] for r, t in rows])
            cov = np.array([r[m][1] <= t[m] <= r[m][2] for r, t in rows])
            res[m]["bias"].append(e.mean()); res[m]["sd"].append(e.std(ddof=1)); res[m]["cov"].append(cov.mean())
            res[m]["c3"].append(0.80 <= cov.mean() <= 0.95)
            if m in ("TST", "SE"):
                res[m]["c1"].append(abs(e.mean()) <= dict(TST=10, SE=2)[m] and e.std(ddof=1) < rules_mod.WITHIN_SD[m])
            if rows[0][0][m][4] == "reliable":
                res[m]["c4"].append(np.mean(np.abs(e) <= rules_mod.WITHIN_SD[m]) >= 0.85)
    return res


def main(which):
    load = nights_ucddb if which == "ucddb" else (lambda rules: nights_dod(rules, which))
    lines = [f"Site calibration on {which.upper()} ({'exploratory' if which == 'ucddb' else 'clean, frozen before scoring'}); "
             f"{SPLITS} random splits"]
    for rules in (("v3",) if which == "dodo" else ("v1", "v2")):
        r = Profile(rules).rules
        nights = load(rules)
        for k in ((3, 5, 10) if which == "ucddb" else (5,)):
            res = evaluate(nights, r, k)
            lines += ["", f"## {rules}, k = {k} calibration nights, {len(nights) - k} test nights per split",
                      "metric  bias   errSD  coverage  C1 pass  C3 pass  C4 pass   (share of splits)"]
            for m in NAMES:
                x = res[m]
                f = lambda v: f"{np.mean(v):5.0%}" if v else "    -"
                lines.append(f"{m:6s}  {np.mean(x['bias']):+5.1f}  {np.mean(x['sd']):5.1f}  {np.mean(x['cov']):6.0%}    "
                             f"{f(x['c1'])}    {f(x['c3'])}    {f(x['c4'])}")
    out = ROOT / f"results/{which}_site_calibration.txt"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
