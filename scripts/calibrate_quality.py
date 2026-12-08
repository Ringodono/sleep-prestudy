"""Run the quality gate on every Sleep-EDF night (pilot windows) and report the margins.
Run: .venv/bin/python scripts/calibrate_quality.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
CH = ("EEG Fpz-Cz", "EOG horizontal")


def one(args):
    kind, psg, off = args
    from sleeprc.edf import load_recording
    from sleeprc.quality import check, epoch_stats
    from common import read_hypnogram
    from sleepedf import CODE
    rec = load_recording(psg, CH)
    n = rec.n_epochs(CH[0])
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    y = np.full(n, -1)
    for o, d, t in read_hypnogram(hyp):
        y[int(o // 30):int(o // 30) + int(d // 30)] = CODE.get(t, -1)
    a = rec.epoch_at(off); b = min(np.where(y > 0)[0][-1] + 61, n)
    q = check(rec, CH, a, b)
    st = {c: epoch_stats(*rec.signals[c], a, b) for c in CH}
    return dict(kind=kind, file=psg.name, passed=q["passed"], bad=q["bad_epoch_fraction"], hours=(b - a) / 120,
                **{f"med_{i}": q["channels"][c]["median_epoch_sd_uv"] for i, c in enumerate(CH)},
                **{f"minsd_{i}": float(st[c][0].min()) for i, c in enumerate(CH)},
                **{f"maxptp_{i}": float(st[c][1].max()) for i, c in enumerate(CH)},
                **{f"p999ptp_{i}": float(np.percentile(st[c][1], 99.9)) for i, c in enumerate(CH)})


def main():
    sys.path.insert(0, str(ROOT / "src"))
    from telemetry import sheet
    E = ROOT / "data/raw/sleep-edfx"
    sc = pd.read_excel(E / "SC-subjects.xls", engine="xlrd")
    jobs = []
    for p in sorted((E / "sleep-cassette").glob("*-PSG.edf")):
        r = sc[(sc.subject == int(p.name[3:5])) & (sc.night == int(p.name[5]))].iloc[0]
        jobs.append(("cassette", p, r.LightsOff))
    st = sheet().set_index("subject")
    for p in sorted((E / "sleep-telemetry").glob("*-PSG.edf")):
        r = st.loc[int(p.name[3:5])]
        jobs.append(("telemetry", p, r.placebo_off if r.placebo_night == int(p.name[5]) else r.tema_off))
    with ProcessPoolExecutor(4) as pool:
        D = pd.DataFrame(list(pool.map(one, jobs)))
    D.to_csv(ROOT / "results/quality_calibration.csv", index=False)
    lines = [f"Quality gate on {len(D)} Sleep-EDF nights: {int(D.passed.sum())} passed, {int((~D.passed).sum())} rejected",
             f"bad-epoch fraction: median {D.bad.median():.3f}, max {D.bad.max():.3f} (limit 0.20)",
             f"window hours: min {D.hours.min():.1f}",
             f"median epoch SD (µV) EEG {D.med_0.min():.1f}-{D.med_0.max():.1f}, EOG {D.med_1.min():.1f}-{D.med_1.max():.1f} (limits 2-300)",
             f"99.9th pct epoch ptp (µV) EEG max {D.p999ptp_0.max():.0f}, EOG max {D.p999ptp_1.max():.0f}; absolute max EEG {D.maxptp_0.max():.0f}, EOG {D.maxptp_1.max():.0f} (artefact limit: epoch SD > 10 x channel median SD)",
             f"min epoch SD (µV) EEG {D.minsd_0.min():.2f}, EOG {D.minsd_1.min():.2f} (flat limit 0.5)"]
    if (~D.passed).any():
        lines.append("rejected: " + ", ".join(D.file[~D.passed]))
    (ROOT / "results/quality_calibration.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
