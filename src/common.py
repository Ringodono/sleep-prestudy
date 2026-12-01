"""Shared helpers: EDF reading, signal features and subject-wise cross-validation."""
import re
from pathlib import Path

import lightgbm as lgb
import numpy as np
from scipy.signal import welch
from scipy.stats import kurtosis, skew
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
RAW, RES = ROOT / "data/raw", ROOT / "results"
STAGES = ["W", "N1", "N2", "N3", "REM"]
BANDS = [(0.5, 2), (2, 4), (4, 8), (8, 11), (11, 16), (16, 30)]


def read_edf(path, want=None):
    """Return {label: (signal in physical units, sampling rate)} and raw channel data.

    Minimal reader; tolerates the slightly non-standard headers of UCDDB.
    """
    buf = Path(path).read_bytes()
    text = lambda a, b: buf[a:b].decode("latin-1").strip()
    header, n_rec, dur, ns = int(text(184, 192)), int(text(236, 244)), float(text(244, 252)), int(text(252, 256))
    pos, fields = 256, []
    for width in (16, 80, 8, 8, 8, 8, 8, 80, 8, 32):
        fields.append([text(pos + i * width, pos + (i + 1) * width) for i in range(ns)])
        pos += ns * width
    labels, _, _, pmin, pmax, dmin, dmax, _, nsamp, _ = fields
    nsamp = [int(x) for x in nsamp]
    per_record = sum(nsamp)
    available = (len(buf) - header) // (2 * per_record)
    n_rec = available if n_rec <= 0 else min(n_rec, available)
    data = np.frombuffer(buf, "<i2", count=n_rec * per_record, offset=header).reshape(n_rec, per_record)
    out, start = {}, 0
    for i, label in enumerate(labels):
        chunk = data[:, start:start + nsamp[i]]
        start += nsamp[i]
        if want is not None and label not in want:
            continue
        lo, hi, dlo, dhi = float(pmin[i]), float(pmax[i]), float(dmin[i]), float(dmax[i])
        scale = (hi - lo) / (dhi - dlo)
        out[label] = ((chunk.ravel().astype(np.float32) - dlo) * scale + lo, nsamp[i] / dur)
    return out, labels


def read_hypnogram(path):
    """(onset seconds, duration seconds, text) from an EDF+ annotation file."""
    buf = Path(path).read_bytes()
    body = buf[int(buf[184:192]):]
    found = re.findall(rb"\+(\d+(?:\.\d+)?)\x15(\d+(?:\.\d+)?)\x14([^\x14\x00]+)\x14", body)
    return [(float(o), float(d), t.decode()) for o, d, t in found]


def spectral_features(x, fs):
    """Features of one 30 s epoch: log total power, relative band powers, shape."""
    f, p = welch(x, fs=fs, nperseg=int(4 * fs))
    total = p[(f >= 0.5) & (f < 30)].sum() + 1e-12
    rel = [p[(f >= a) & (f < b)].sum() / total for a, b in BANDS]
    zero = np.mean(np.diff(np.signbit(x - x.mean())))
    return [np.log(total), *rel, np.std(x), skew(x), kurtosis(x), zero, np.ptp(x)]


def add_context(F, k=2):
    """Append the features of the k previous and next epochs of the same night."""
    shifted = [F[np.clip(np.arange(len(F)) + s, 0, len(F) - 1)] for s in range(-k, k + 1)]
    return np.hstack(shifted)


def cross_predict(X, y, groups, folds=10, seed=0):
    """Out-of-fold class probabilities; one subject is never in both train and test."""
    P = np.zeros((len(y), int(y.max()) + 1))
    for train, test in GroupKFold(folds).split(X, y, groups):
        model = lgb.LGBMClassifier(
            n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=seed,
            deterministic=True, force_col_wise=True, verbose=-1)
        model.fit(X[train], y[train])
        P[np.ix_(test, model.classes_.astype(int))] = model.predict_proba(X[test])
    return P
