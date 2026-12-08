"""Cache epoch features, labels and stage probabilities for the external nights (UCDDB, DOD-H).

Uses the same analysis windows as the scored blind runs (v2 reports), the same channels
(C3 EEG + horizontal EOG) and, for UCDDB, the same amplitude rescaling. Stores per night:
dataset, record, X (raw team features, window), y (reference stages: UCDDB expert, DOD 5-scorer
consensus), scorers (DOD only: the five hypnograms in the window), P_yasa, P_v2, age, male.
Output: data/external_nights.pkl. Run: .venv/bin/python src/external_cache.py
"""
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))


def one(job):
    import warnings
    warnings.filterwarnings("ignore")
    from sleeprc.edf import Recording, load_recording
    from sleeprc.features import channel_features
    from sleeprc.quality import rescale_to_reference
    from sleeprc.stager import V2Stager, night_norm
    dataset, rid, path, rep_path, meta = job
    rep = json.loads(Path(rep_path).read_text())
    a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
    if dataset == "ucddb":
        import ucddb_run as u
        ch = ("C3A2", "Lefteye-RightEye")
        rec = rescale_to_reference(load_recording(path, ch), ch)
        st = np.loadtxt(u.UCD / f"{rid}_stage.txt", dtype=int)
        y_full = np.array([u.CODE.get(int(s), -1) for s in st])
        scorers = None
    else:
        import dod_run as d
        ch = ("C3_M2", "EOG1-EOG2")
        rec = d.load(path, *ch)
        hyps = d.scorer_hypnograms(rid)
        y_full = d.consensus(hyps)
        scorers = np.array([h for h in hyps.values()])
    n = rec.n_epochs(ch[0])
    X = np.hstack([channel_features(*rec.signals[c], n) for c in ch])[a:b]
    y = np.full(b - a, -1)
    m = min(len(y_full), b) - a
    y[:m] = y_full[a:a + m]
    if scorers is not None:
        S = np.full((scorers.shape[0], b - a), -1)
        S[:, :m] = scorers[:, a:a + m]
        scorers = S
    st = V2Stager(*ch, meta.get("age"), meta.get("male"))
    P_v2 = st.predict_window(rec, a, b)
    p_norm = st.booster.predict(night_norm(X))
    P_yasa = 2 * P_v2 - p_norm
    return dict(dataset=dataset, record=rid, X=X, y=y, scorers=scorers, P_yasa=P_yasa, P_v2=P_v2, **meta)


def jobs():
    out = []
    det = pd.read_excel(ROOT / "data/raw/ucddb/SubjectDetails.xls")
    for f in sorted((ROOT / "results/ucddb/C3A2_LefteyemRightEye_rescaled").glob("*_v2.json")):
        rid = f.stem.rsplit("_", 1)[0]
        r = det[det["Study Number"].str.lower() == rid].iloc[0]
        out.append(("ucddb", rid, ROOT / f"data/raw/ucddb/{rid}.rec", f, dict(age=int(r.Age), male=r.Gender == "M")))
    for f in sorted((ROOT / "results/dod/C3_M2_EOG1mEOG2").glob("*_v2.json")):
        rid = f.stem.rsplit("_", 1)[0]
        out.append(("dod", rid, ROOT / f"data/raw/dod/dodh/{rid}.h5", f, dict(age=None, male=None)))
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        nights = list(pool.map(one, jobs()))
    (ROOT / "data/external_nights.pkl").write_bytes(pickle.dumps(nights))
    for ds in ("ucddb", "dod"):
        N = [n for n in nights if n["dataset"] == ds]
        acc = np.mean(np.concatenate([(n["P_v2"].argmax(1) == n["y"])[n["y"] >= 0] for n in N]))
        print(ds, len(N), "nights; v2 epoch accuracy", round(float(acc), 3))
