"""YASA stage probabilities on the pilot's analysis windows (Week 10 stager trial).

YASA (Vallat and Walker, 2021) is pre-trained on other datasets, so it is applied
zero-shot: no Sleep-EDF night is used to train it. Inputs: EEG Fpz-Cz, EOG horizontal,
age and sex from the subject sheets (the cassette EMG is a 1 Hz envelope, not usable).
Window: identical to the pilot (lights-off to 30 min after the last scored sleep epoch),
cropped before staging. Output: data/yasa_probs.pkl with, per night, probabilities in
the order W, N1, N2, N3, REM and the staging time in seconds.
Run with the YASA environment: .venv-yasa/bin/python src/yasa_probs.py
"""
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
EDF = ROOT / "data/raw/sleep-edfx"
CODE = {"Sleep stage W": 0, "Sleep stage 1": 1, "Sleep stage 2": 2,
        "Sleep stage 3": 3, "Sleep stage 4": 3, "Sleep stage R": 4}
ORDER = ["W", "N1", "N2", "N3", "R"]


def read_edf(path, want):
    from common import read_edf as r
    return r(path, want=want)


def hypnogram(path):
    from common import read_hypnogram
    return read_hypnogram(path)


def start_time(psg):
    head = psg.read_bytes()[:256].decode("ascii")
    return datetime.strptime(head[168:176] + " " + head[176:184], "%d.%m.%y %H.%M.%S")


def job(args):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import mne
    import yasa
    mne.set_log_level("ERROR")
    kind, psg, off, age, male = args
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    sig, _ = read_edf(psg, {"EEG Fpz-Cz", "EOG horizontal"})
    x, fs = sig["EEG Fpz-Cz"]
    n = int(len(x) / fs // 30)
    y = np.full(n, -1)
    for o, d, t in hypnogram(hyp):
        y[int(o // 30):int(o // 30) + int(d // 30)] = CODE.get(t, -1)
    st = start_time(psg)
    off_dt = datetime.combine(st.date(), off)
    if off_dt < st - timedelta(hours=6):
        off_dt += timedelta(days=1)
    a = max(int((off_dt - st).total_seconds() // 30), 0)
    b = min(np.where(y > 0)[0][-1] + 61, n)
    step = int(round(30 * fs))
    data = np.vstack([sig[c][0][a * step:b * step] for c in ("EEG Fpz-Cz", "EOG horizontal")]) * 1e-6  # uV -> V
    info = mne.create_info(["EEG", "EOG"], fs, ["eeg", "eog"])
    raw = mne.io.RawArray(data, info, verbose=False)
    t0 = time.perf_counter()
    ss = yasa.SleepStaging(raw, eeg_name="EEG", eog_name="EOG", metadata=dict(age=int(age), male=bool(male)))
    hyp_y = ss.predict()
    pr = hyp_y.proba
    pr.columns = [str(c).upper() for c in pr.columns]
    proba = pr[["WAKE", "N1", "N2", "N3", "REM"]].to_numpy()
    secs = time.perf_counter() - t0
    subj, night = int(psg.name[3:5]), int(psg.name[5])
    return (kind, subj, night), dict(P=proba, y=y[a:b], seconds=secs)


def tasks():
    out = []
    sc = pd.read_excel(EDF / "SC-subjects.xls", engine="xlrd")
    for psg in sorted((EDF / "sleep-cassette").glob("*-PSG.edf")):
        s, nt = int(psg.name[3:5]), int(psg.name[5])
        r = sc[(sc.subject == s) & (sc.night == nt)].iloc[0]
        out.append(("cassette", psg, r.LightsOff, r.age, r["sex (F=1)"] != 1))
    st = pd.read_excel(EDF / "ST-subjects.xls", engine="xlrd", header=None, skiprows=2)
    st.columns = ["subject", "age", "sex", "placebo_night", "placebo_off", "tema_night", "tema_off"]
    st = st.dropna(subset=["subject"]).astype({"subject": int, "placebo_night": int, "tema_night": int}).set_index("subject")
    for psg in sorted((EDF / "sleep-telemetry").glob("*-PSG.edf")):
        s, nt = int(psg.name[3:5]), int(psg.name[5])
        r = st.loc[s]
        off = r.placebo_off if r.placebo_night == nt else r.tema_off
        out.append(("telemetry", psg, off, r.age, r.sex != 1))
    return out


def main():
    path = ROOT / "data/yasa_probs.pkl"
    done = pickle.loads(path.read_bytes()) if path.exists() else {}
    todo = [t for t in tasks() if (t[0], int(t[1].name[3:5]), int(t[1].name[5])) not in done]
    print(f"{len(done)} cached, {len(todo)} to stage", flush=True)
    with ProcessPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (key, res) in enumerate(pool.map(job, todo), 1):
            done[key] = res
            if i % 10 == 0 or i == len(todo):
                path.write_bytes(pickle.dumps(done))
                print(f"{i}/{len(todo)} {key} {res['seconds']:.1f} s", flush=True)


if __name__ == "__main__":
    main()
