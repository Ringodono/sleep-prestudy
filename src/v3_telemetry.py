"""Re-derive the cohort reference and the C5 (individual change) result for v3 on the Sleep-EDF telemetry
study (22 people, placebo and temazepam night). v3 carried both over from v2 (pilot windows); see
docs/rules/v3_default.md, Kısıtlar.

No telemetry person is in any v3 training data (window finder and stager: cassette people; half-widths:
cassette, UCDDB, DOD-H). The telemetry nights were used in earlier versions, so this is not a clean test.
Each night goes through the product exactly (sleeprc.report.night, v3 profile, lights-off and age/sex from the
subject sheet). Expert metrics in the same window, unscored epochs dropped.
  C5 (frozen rule, v2 freeze): a change is meaningful if |expert change| > within-person SD; reported if
     |tool change| > v3 CHANGE_THRESHOLD; caught = reported, meaningful, same sign; false = reported otherwise.
     Validated if TST/SE, >= 5 meaningful changes, caught >= 50% of them and <= 2 false reports.
  cohort reference: mean tool change (temazepam - placebo) with t-based 95% CI; expert mean alongside.
Run: .venv\\Scripts\\python.exe -I -u src/v3_telemetry.py   -> results/v3_telemetry.txt, results/v3_telemetry_nights.csv
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc import rules_v3 as R3  # noqa: E402
from sleeprc.metrics import NAMES  # noqa: E402

EDF = ROOT / "data/raw/sleep-edfx"
CODE = {"Sleep stage W": 0, "Sleep stage 1": 1, "Sleep stage 2": 2, "Sleep stage 3": 3, "Sleep stage 4": 3, "Sleep stage R": 4}


def jobs():
    st = pd.read_excel(EDF / "ST-subjects.xls", engine="xlrd", header=None, skiprows=2)
    st.columns = ["subject", "age", "sex", "placebo_night", "placebo_off", "tema_night", "tema_off"]
    st = st.dropna(subset=["subject"]).astype({"subject": int, "placebo_night": int, "tema_night": int}).set_index("subject")
    out = []
    for psg in sorted((EDF / "sleep-telemetry").glob("*-PSG.edf")):
        s, nt = int(psg.name[3:5]), int(psg.name[5])
        r = st.loc[s]
        drug = "placebo" if r.placebo_night == nt else "temazepam"
        off = r.placebo_off if drug == "placebo" else r.tema_off
        out.append((str(psg), s, drug, off, int(r.age), r.sex != 1))
    return out


def run(job):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import warnings
    warnings.filterwarnings("ignore")
    from common import read_hypnogram
    from sleeprc.edf import load_recording
    from sleeprc.metrics import hard
    from sleeprc.report import Profile, night
    from sleeprc.stager import V2Stager
    path, s, drug, off, age, male = job
    stager = V2Stager("EEG Fpz-Cz", "EOG horizontal", age, male)
    rec = load_recording(path, stager.channels)
    rep, internals = night(rec, stager, lights_off=off, profile=Profile("v3"))
    a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
    psg = Path(path)
    y = np.full(b + 10, -1)
    for on, du, t in read_hypnogram(next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))):
        i = int(on // 30)
        if i < len(y):
            y[i:i + int(du // 30)] = CODE.get(t, -1)
    yw = y[a:b]
    t = hard(yw[yw >= 0])
    e = internals["change_estimate"]
    return dict(subject=s, drug=drug, passed=rep["quality"]["passed"], hard_night=rep["night_difficulty"]["hard_night"],
                win_min=(b - a) / 2, **{f"est_{k}": e[k] for k in NAMES}, **{f"true_{k}": t[k] for k in NAMES})


def main():
    from scipy import stats
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 2))) as pool:
        rows = list(pool.map(run, jobs()))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "results/v3_telemetry_nights.csv", index=False)
    pv = D.pivot(index="subject", columns="drug")
    L = ["v3 on the Sleep-EDF telemetry study (22 people, temazepam vs placebo); not a clean test (seen in earlier versions),",
         f"but no telemetry person is in any v3 training data. Quality gate passed {int(D.passed.sum())}/{len(D)}; "
         f"hard night flagged placebo {int(D[D.drug == 'placebo'].hard_night.sum())}, temazepam {int(D[D.drug == 'temazepam'].hard_night.sum())}.", "",
         "## Single nights (44): tool minus expert",
         "metric  bias    SD    | v3 half-width  coverage"]
    for k in NAMES:
        e = D[f"est_{k}"] - D[f"true_{k}"]
        L.append(f"{k:6s}  {e.mean():+6.1f} {e.std(ddof=1):5.1f}  |  {R3.HALF_WIDTH[k]:6.1f}       {np.mean(np.abs(e) <= R3.HALF_WIDTH[k]):4.0%}")
    L += ["", "## Change temazepam - placebo (22 people)",
          "metric  expert mean [95% CI]       tool mean [95% CI]   r(person)  meaningful  caught  false  C5 (frozen rule)"]
    ref, c5 = {}, {}
    for k in NAMES:
        de = pv[(f"true_{k}", "temazepam")] - pv[(f"true_{k}", "placebo")]
        dm = pv[(f"est_{k}", "temazepam")] - pv[(f"est_{k}", "placebo")]
        ci = lambda v: (v.mean(), *(v.mean() + np.array([-1, 1]) * stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))))
        ce, cm = ci(de), ci(dm)
        mf, rp, same = np.abs(de) > R3.WITHIN_SD[k], np.abs(dm) > R3.CHANGE_THRESHOLD[k], np.sign(dm) == np.sign(de)
        nm, caught, false = int(mf.sum()), int((rp & mf & same).sum()), int((rp & ~(mf & same)).sum())
        c5[k] = bool(k in ("TST", "SE") and nm >= 5 and caught / max(nm, 1) >= 0.5 and false <= 2)
        ref[k] = tuple(round(float(x), 1) for x in cm)
        L.append(f"{k:6s}  {ce[0]:+6.1f} [{ce[1]:+6.1f}, {ce[2]:+6.1f}]   {cm[0]:+6.1f} [{cm[1]:+6.1f}, {cm[2]:+6.1f}]   "
                 f"{np.corrcoef(de, dm)[0, 1]:5.2f}     {nm:3d}       {caught:3d}    {false:3d}   {'validated' if c5[k] else 'not validated'}")
    L += ["", "Carried-over v2 values in rules_v3: COHORT_REFERENCE = " + str(R3.COHORT_REFERENCE),
          "Re-derived for v3 (tool mean and 95% CI):      " + str(ref),
          "C5 re-derived: " + str(c5)]
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_telemetry.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
