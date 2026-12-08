"""Check that the library's v2 stager reproduces the trial's v2 probabilities (data/v2_probs.pkl +
data/yasa_probs.pkl) on telemetry nights, given the trial's window. Run: python scripts/check_v2_against_trial.py 8"""
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc.edf import load_recording  # noqa: E402
from sleeprc.metrics import change_estimate  # noqa: E402
from sleeprc.stager import V2Stager  # noqa: E402
from common import read_hypnogram  # noqa: E402
from sleepedf import CODE  # noqa: E402
from telemetry import sheet  # noqa: E402

N = pickle.loads((ROOT / "data/v2_probs.pkl").read_bytes()); Y = pickle.loads((ROOT / "data/yasa_probs.pkl").read_bytes())
worst = 0
for subj in [int(s) for s in sys.argv[1:]] or [8]:
    row = sheet().set_index("subject").loc[subj]
    for nightno, off in ((row.placebo_night, row.placebo_off), (row.tema_night, row.tema_off)):
        psg = next((ROOT / "data/raw/sleep-edfx/sleep-telemetry").glob(f"ST7{subj:02d}{nightno}*-PSG.edf"))
        hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
        st = V2Stager(age=int(row.age), male=row.sex != 1)
        rec = load_recording(psg, st.channels)
        n = rec.n_epochs(st.channels[0]); y = np.full(n, -1)
        for o, d, t in read_hypnogram(hyp):
            y[int(o // 30):int(o // 30) + int(d // 30)] = CODE.get(t, -1)
        a = rec.epoch_at(off); b = min(np.where(y > 0)[0][-1] + 61, n)
        mine = change_estimate(st.predict_window(rec, a, b))
        key = ("telemetry", subj, nightno)
        ref = change_estimate((N[key] + Y[key]["P"]) / 2)
        d = max(abs(mine[k] - ref[k]) for k in mine); worst = max(worst, d)
        print(subj, nightno, {k: round(mine[k], 1) for k in mine}, f"max diff {d:.3f}")
print(f"largest difference from the trial: {worst:.3f}")
