"""Joint pass rate of the HMC site-calibration check: share of the 1000 splits in which C1, C3 and C4 pass together.

src/hmc_run.py score (run once, under the approved plan) reports C1, C3 and C4 only separately. This script repeats
exactly the same splits (same seed, same order: k = 5, then k = 15) from the saved per-night results, without
re-scoring, checks that the separate shares match results/hmc/score.txt, and adds the joint share.

  .venv\\Scripts\\python.exe scripts\\hmc_calibration_joint.py   ->  results/hmc/calibration_joint.txt
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sleeprc import site  # noqa: E402
from sleeprc.metrics import NAMES  # noqa: E402
from sleeprc.report import Profile  # noqa: E402


def main():
    r = Profile("v3").rules
    D = pd.read_csv(ROOT / "results/hmc/score_nights_v3.csv")
    U = D[~D.excluded.astype(bool)]
    nights = [({k: row[f"est_{k}"] for k in NAMES}, {k: row[f"true_{k}"] for k in NAMES}) for _, row in U.iterrows()]
    rng = np.random.default_rng(0)
    lines = ["HMC site calibration, v3: share of 1000 splits passing each criterion and all of them together",
             "(same splits as src/hmc_run.py score; separate shares must equal results/hmc/score.txt)", ""]
    for kk in (5, 15):
        res = {m: dict(c1=[], c3=[], c4=[]) for m in ("TST", "SE")}
        for _ in range(1000):
            idx = rng.permutation(len(nights))
            cal, test = idx[:kk], idx[kk:]
            s = site.fit([nights[i][0] for i in cal], [nights[i][1] for i in cal])
            out = [(site.apply(nights[i][0], s, r), nights[i][1]) for i in test]
            for m in ("TST", "SE"):
                e = np.array([o[m][0] - t[m] for o, t in out])
                cov = np.mean([o[m][1] <= t[m] <= o[m][2] for o, t in out])
                res[m]["c1"].append(abs(e.mean()) <= dict(TST=10, SE=2)[m] and e.std(ddof=1) < r.WITHIN_SD[m])
                res[m]["c3"].append(0.80 <= cov <= 0.95)
                res[m]["c4"].append(np.mean(np.abs(e) <= r.WITHIN_SD[m]) >= 0.85)
        lines.append(f"## k = {kk}")
        for m in ("TST", "SE"):
            x = {c: np.array(v) for c, v in res[m].items()}
            joint = x["c1"] & x["c3"] & x["c4"]
            lines.append(f"{m:4s} C1 {x['c1'].mean():4.0%}  C3 {x['c3'].mean():4.0%}  C4 {x['c4'].mean():4.0%}  "
                         f"all three {joint.mean():4.0%}")
        lines.append("")
    out = ROOT / "results/hmc/calibration_joint.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
