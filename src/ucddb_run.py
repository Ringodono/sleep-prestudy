"""Week 12 UCDDB stress test (single run), in two separate steps.

  blind   run v1 and v2 on every UCDDB night WITHOUT reading the expert stages; saves the reports
          (results/ucddb/<channel tag>/<record>_<rules>.json). Safe to run before the test plan:
          it reads no outcome.
  score   compute C1, C3, C4 against the expert stages for the saved reports. Refuses to run
          unless the signed test plan docs/test_plan/ucddb_plan.md exists, so the EEG/EOG
          channels and all criteria are fixed before any outcome is seen. Run once.

Window: no lights-off times exist; recordings start at the PSG start (lights out), so the window
runs from the recording start to 30 min after the last predicted sleep epoch (frozen product rule).
UCDDB files carry no physical calibration (unit 'NV', range 0-1), so the quality gate rejects
them unless --rescale is given; whether to rescale is a test-plan decision.
Usage: .venv/bin/python src/ucddb_run.py blind --eeg C4A1 --eog Lefteye-RightEye --rescale
       .venv/bin/python src/ucddb_run.py score --eeg C4A1 --eog Lefteye-RightEye
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.edf import load_recording  # noqa: E402
from sleeprc.quality import rescale_to_reference  # noqa: E402
from sleeprc.metrics import NAMES, hard  # noqa: E402
from sleeprc.report import Profile, night  # noqa: E402
from sleeprc.stager import LightGBMStager, V2Stager  # noqa: E402

UCD = ROOT / "data/raw/ucddb"
CODE = {0: 0, 1: 4, 2: 1, 3: 2, 4: 3, 5: 3}  # UCDDB: 0 W, 1 REM, 2 S1, 3 S2, 4 S3, 5 S4; others unscored
PLAN = ROOT / "docs/test_plan/ucddb_plan.md"


def tag(eeg, eog, rescale=False):
    return f"{eeg}_{eog}".replace("-", "m") + ("_rescaled" if rescale else "")


def blind(eeg, eog, rescale=False):
    sheet = pd.read_excel(UCD / "SubjectDetails.xls")[["Study Number", "Age", "Gender"]]  # metadata only
    out = ROOT / "results/ucddb" / tag(eeg, eog, rescale)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for rec_path in sorted(UCD.glob("ucddb*.rec")):
        rid = rec_path.stem
        meta = sheet[sheet["Study Number"].str.lower() == rid].iloc[0]
        for rules, make in (("v1", lambda: LightGBMStager(eeg, eog)),
                            ("v2", lambda: V2Stager(eeg, eog, int(meta.Age), meta.Gender == "M"))):
            t = time.perf_counter()
            stager = make()
            rec = load_recording(rec_path, stager.channels)
            if rescale:
                rec = rescale_to_reference(rec, stager.channels)
            rep, _ = night(rec, stager, profile=Profile(rules))
            rep["seconds"] = round(time.perf_counter() - t, 2)
            (out / f"{rid}_{rules}.json").write_text(json.dumps(rep) + "\n")
            rows.append(dict(record=rid, rules=rules, quality=rep["quality"]["passed"],
                             bad=rep["quality"]["bad_epoch_fraction"], hours=rep["window"]["minutes"] / 60,
                             seconds=rep["seconds"], reasons="; ".join(rep["quality"]["reasons"])))
            print(rows[-1], flush=True)
    D = pd.DataFrame(rows)
    D.to_csv(out / "blind_summary.csv", index=False)
    print(f"\n{tag(eeg, eog, rescale)}: quality passed v1 {int(D[D.rules == 'v1'].quality.sum())}/{(D.rules == 'v1').sum()}, "
          f"v2 {int(D[D.rules == 'v2'].quality.sum())}/{(D.rules == 'v2').sum()}; "
          f"time per night median {D.seconds.median():.1f} s, max {D.seconds.max():.1f} s")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def score(eeg, eog, rescale=False):
    if not PLAN.exists():
        sys.exit(f"refusing to score: {PLAN.relative_to(ROOT)} (signed test plan) is missing")
    folder = ROOT / "results/ucddb" / tag(eeg, eog, rescale)
    lines = [f"UCDDB single run, channels {eeg} + {eog}; criteria as frozen (proposal Section 3; v2: rules_v2.py)"]
    for rules in ("v1", "v2"):
        r = Profile(rules).rules
        rows = []
        for f in sorted(folder.glob(f"*_{rules}.json")):
            rep = json.loads(f.read_text())
            if rep["metrics"] is None:
                rows.append(dict(record=f.stem, excluded=True)); continue
            st = np.loadtxt(UCD / f"{f.stem.rsplit('_', 1)[0]}_stage.txt", dtype=int)
            y = np.array([CODE.get(int(s), -1) for s in st])
            a, b = rep["window"]["start_epoch"], min(rep["window"]["end_epoch"], len(y))
            yw = y[a:b]
            true = hard(yw[yw >= 0])
            row = dict(record=f.stem, excluded=False)
            for k in NAMES:
                m = rep["metrics"][k]
                row[f"err_{k}"] = m["value"] - true[k]
                row[f"cov_{k}"] = m["range90"][0] <= true[k] <= m["range90"][1]
                row[f"lab_{k}"] = m["label"]
            rows.append(row)
        D = pd.DataFrame(rows)
        U = D[~D.excluded]
        lines += ["", f"## {rules} ({r.RULES_VERSION}): {len(U)} nights scored, {int(D.excluded.sum())} withheld by the quality gate",
                  "metric  bias    errSD  withinSD  C1     coverage  95% CI       C3 (80-95%)  C4 (>=85% within SD, reliable only)"]
        for k in NAMES:
            e = U[f"err_{k}"]; cov = U[f"cov_{k}"]
            lo, hi = wilson(int(cov.sum()), len(cov))
            c1 = ""
            if k in ("TST", "SE"):
                c1 = "pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < r.WITHIN_SD[k] else "FAIL"
            c4 = ""
            if (U[f"lab_{k}"] == "reliable").all():
                w = np.mean(np.abs(e) <= r.WITHIN_SD[k]); c4 = f"{w:.0%} {'pass' if w >= 0.85 else 'FAIL'}"
            lines.append(f"{k:6s}  {e.mean():+6.1f}  {e.std(ddof=1):6.1f}  {r.WITHIN_SD[k]:6.1f}    {c1:5s}  {cov.mean():5.0%}     "
                         f"[{lo:.0%}, {hi:.0%}]  {'pass' if 0.80 <= cov.mean() <= 0.95 else 'FAIL':11s}  {c4}")
    (folder / "score.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["blind", "score"])
    ap.add_argument("--eeg", required=True)
    ap.add_argument("--eog", required=True)
    ap.add_argument("--rescale", action="store_true", help="scale to the Sleep-EDF reference amplitude (UCDDB has no calibration)")
    a = ap.parse_args()
    (blind if a.step == "blind" else score)(a.eeg, a.eog, a.rescale)
