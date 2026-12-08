"""Check that the library reproduces the pilot on held-out telemetry nights.

The default stager equals the pilot's 'transfer' model (trained on cassette nights only),
so on telemetry nights its soft metrics must match data/telemetry_metrics.csv when the
pilot's analysis window (lights-off from the sheet to 30 min after the last scored sleep)
is used. Run from the repository root: python scripts/check_against_pilot.py [subject ...]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc.edf import load_recording  # noqa: E402
from sleeprc.metrics import change_estimate  # noqa: E402
from sleeprc.stager import LightGBMStager  # noqa: E402
from common import read_hypnogram  # noqa: E402
from sleepedf import CODE  # noqa: E402
from telemetry import sheet  # noqa: E402

pilot = pd.read_csv(ROOT / "data/telemetry_metrics.csv")
stager = LightGBMStager()
subjects = [int(s) for s in sys.argv[1:]] or [8]
worst = 0.0
for subj in subjects:
    row = sheet().set_index("subject").loc[subj]
    for drug, nightno, off in (("placebo", row.placebo_night, row.placebo_off), ("temazepam", row.tema_night, row.tema_off)):
        psg = next((ROOT / "data/raw/sleep-edfx/sleep-telemetry").glob(f"ST7{subj:02d}{nightno}*-PSG.edf"))
        hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
        rec = load_recording(psg, stager.channels)
        P = stager.predict_proba(rec)
        y = np.full(len(P), -1)
        for o, d, t in read_hypnogram(hyp):
            y[int(o // 30):int(o // 30) + int(d // 30)] = CODE.get(t, -1)
        a = rec.epoch_at(off); b = min(np.where(y > 0)[0][-1] + 61, len(P))
        mine = change_estimate(P[a:b])
        ref = pilot[(pilot.subject == subj) & (pilot.drug == drug)].iloc[0]
        diffs = {k: mine[k] - ref[f"transfer_{k}"] for k in mine}
        worst = max(worst, max(abs(v) for v in diffs.values()))
        print(f"subject {subj} {drug:9s} " + "  ".join(f"{k} {mine[k]:6.1f} (pilot {ref[f'transfer_{k}']:6.1f})" for k in mine))
print(f"largest difference from the pilot: {worst:.3f}")
sys.exit(0 if worst < 0.5 else 1)
