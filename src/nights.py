"""Per-night epoch features, labels and out-of-fold stage probabilities, cached.

cassette()  Sleep-EDF cassette subset, EEG Fpz-Cz + EOG, lights-off window
watch()     Apple Watch set (sleep-accel), motion + heart rate, whole recording
Each returns a list of dicts: subject, night, y (stages, -1 = unscored), P
(out-of-fold probabilities from subject-wise cross-validation) and X.
Stage codes: cassette 0 W, 1 N1, 2 N2, 3 N3, 4 REM; watch 0 W, 1 NREM, 2 REM.
"""
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

from common import RAW, cross_predict

CACHE = Path(__file__).resolve().parent.parent / "data"


def _cached(name, build):
    path = CACHE / f"nights_{name}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    data = build()
    path.write_bytes(pickle.dumps(data))
    return data


def _oof(nights, folds):
    lab = [n["y"] >= 0 for n in nights]
    X = np.vstack([n["X"][m] for n, m in zip(nights, lab)])
    y = np.concatenate([n["y"][m] for n, m in zip(nights, lab)])
    g = np.concatenate([[n["subject"]] * m.sum() for n, m in zip(nights, lab)])
    P = cross_predict(X, y, g, folds=folds)
    k = P.shape[1]
    start = 0
    for n, m in zip(nights, lab):
        full = np.full((len(n["y"]), k), np.nan)
        full[m] = P[start:start + m.sum()]
        start += m.sum()
        # unscored epochs: borrow the neighbouring scored epochs' probabilities
        bad = np.isnan(full).any(1)
        if bad.any():
            idx = np.flatnonzero(~bad)
            for i in np.flatnonzero(bad):
                full[i] = full[idx[np.argmin(np.abs(idx - i))]]
        n["P"] = full
    return nights


def cassette():
    def build():
        from quality import edf_night
        files = sorted((RAW / "sleep-edfx" / "sleep-cassette").glob("*-PSG.edf"))
        with ProcessPoolExecutor(3) as pool:
            raw = list(pool.map(edf_night, files))
        nights = [dict(subject=s, night=n, X=X, y=y) for s, n, X, y in raw]
        return _oof(nights, folds=10)
    return _cached("cassette", build)


def watch():
    def build():
        import accel
        subjects = sorted(p.name.split("_")[0] for p in (accel.DIR / "labels").glob("*_labeled_sleep.txt"))
        nights = []
        for i, s in enumerate(subjects):
            X, y = accel.night(s)
            nights.append(dict(subject=i, night=1, X=X, y=y))
        return _oof(nights, folds=len(subjects))
    return _cached("watch", build)
