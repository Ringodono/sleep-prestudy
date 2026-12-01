"""Idea 8: train on Sleep-EDF, test on St. Vincent's (UCDDB) and ask whether the
model's own confidence, or a feature-shift score, tells which nights go wrong.

One EEG channel, with different electrode positions (Fpz-Cz vs C3-A2), so the
shift is real. Both sets: 0.3-35 Hz, 100 Hz, scaled by each night's robust spread.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lightgbm as lgb
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt
from scipy.stats import spearmanr
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score

from common import RAW, RES, add_context, cross_predict, read_edf, read_hypnogram, spectral_features
from sleepedf import CODE

UCD = {0: 0, 2: 1, 3: 2, 4: 3, 5: 3, 1: 4}  # coding documented on the dataset page


def features(x, fs, y):
    if int(round(fs)) != 100:
        x = resample_poly(x, 100, int(round(fs)))
    x = sosfiltfilt(butter(4, (0.3, 35), "bandpass", fs=100, output="sos"), x)
    x = x / (np.percentile(np.abs(x - np.median(x)), 75) + 1e-9)
    n = min(len(y), len(x) // 3000)
    y = y[:n]
    asleep = np.where(y > 0)[0]
    keep = np.arange(max(asleep[0] - 60, 0), min(asleep[-1] + 61, n))
    keep = keep[y[keep] >= 0]
    F = np.asarray([spectral_features(x[e * 3000:(e + 1) * 3000], 100) for e in range(n)], np.float32)
    return add_context(F)[keep], y[keep]


def sleepedf_night(psg):
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    x, fs = read_edf(psg, want={"EEG Fpz-Cz"})[0]["EEG Fpz-Cz"]
    y = np.full(int(len(x) / fs // 30), -1)
    for onset, duration, label in read_hypnogram(hyp):
        a = int(onset // 30)
        y[a:a + int(duration // 30)] = CODE.get(label, -1)
    return features(x, fs, y)


def ucd_night(rec):
    signals = read_edf(rec)[0]
    name = next(k for k in signals if k.replace("-", "").upper() == "C3A2")
    codes = (rec.parent / f"{rec.stem}_stage.txt").read_text().split()
    return features(*signals[name], np.array([UCD.get(int(c), -1) for c in codes]))


def main():
    files = sorted((RAW / "sleep-edfx/sleep-cassette").glob("*-PSG.edf"))
    source = [sleepedf_night(f) for f in files]
    X = np.vstack([s[0] for s in source])
    y = np.concatenate([s[1] for s in source])
    groups = np.concatenate([[f.name[3:5]] * len(s[1]) for f, s in zip(files, source)])
    inside = cross_predict(X, y, groups).argmax(1)
    model = lgb.LGBMClassifier(
        n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=20,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=0,
        deterministic=True, force_col_wise=True, verbose=-1).fit(X, y)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    nights, pooled_y, pooled_p = [], [], []
    for rec in sorted((RAW / "ucddb").glob("*.rec")):
        Xt, yt = ucd_night(rec)
        P = model.predict_proba(Xt)
        pred = P.argmax(1)
        shift = np.mean(np.abs((Xt.mean(0) - mu) / sd))
        nights.append((rec.stem, accuracy_score(yt, pred), P.max(1).mean(), shift))
        pooled_y.append(yt)
        pooled_p.append(pred)
    ty, tp = np.concatenate(pooled_y), np.concatenate(pooled_p)
    acc, conf, shift = (np.array([n[i] for n in nights]) for i in (1, 2, 3))
    out = ["EEG only, five stages", "test set                      accuracy  macro-F1  kappa",
           f"Sleep-EDF, unseen subjects    {accuracy_score(y, inside):.3f}     "
           f"{f1_score(y, inside, average='macro'):.3f}     {cohen_kappa_score(y, inside):.3f}",
           f"UCDDB, trained on Sleep-EDF   {accuracy_score(ty, tp):.3f}     "
           f"{f1_score(ty, tp, average='macro'):.3f}     {cohen_kappa_score(ty, tp):.3f}",
           f"UCDDB majority-class accuracy: {np.bincount(ty).max() / len(ty):.3f}", "",
           f"per UCDDB night ({len(nights)}): accuracy min {acc.min():.3f}, median {np.median(acc):.3f}, "
           f"max {acc.max():.3f}"]
    for label, signal in (("mean model confidence", conf), ("feature-shift score", shift)):
        r, p = spearmanr(signal, acc)
        out.append(f"Spearman correlation of {label} with night accuracy: {r:+.2f} (p = {p:.3f})")
    (RES / "transfer.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
