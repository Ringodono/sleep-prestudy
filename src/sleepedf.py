"""Sleep-EDF (20 subjects): channel subsets (idea 1) and deferral to an expert (idea 3)."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score

from common import (RAW, RES, STAGES, add_context, cross_predict, read_edf,
                    read_hypnogram, spectral_features)

CHANNELS = {"Fpz": "EEG Fpz-Cz", "Pz": "EEG Pz-Oz", "EOG": "EOG horizontal", "EMG": "EMG submental"}
CODE = {"Sleep stage W": 0, "Sleep stage 1": 1, "Sleep stage 2": 2,
        "Sleep stage 3": 3, "Sleep stage 4": 3, "Sleep stage R": 4}
SUBSETS = [("Fpz",), ("Pz",), ("EOG",), ("Fpz", "EOG"), ("Fpz", "Pz"),
           ("Fpz", "Pz", "EOG"), ("Fpz", "Pz", "EOG", "EMG")]


def load(psg):
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    sig, _ = read_edf(psg, want=set(CHANNELS.values()))
    n = int(len(sig["EEG Fpz-Cz"][0]) / sig["EEG Fpz-Cz"][1] // 30)
    y = np.full(n, -1)
    for onset, duration, label in read_hypnogram(hyp):
        a = int(onset // 30)
        y[a:a + int(duration // 30)] = CODE.get(label, -1)
    # keep 30 minutes of wake around the sleep period, as is common for this data
    asleep = np.where(y > 0)[0]
    keep = np.arange(max(asleep[0] - 60, 0), min(asleep[-1] + 61, n))
    keep = keep[y[keep] >= 0]
    feats = {}
    for short, label in CHANNELS.items():
        x, fs = sig[label]
        step = int(round(30 * fs))
        rows = []
        for e in range(n):
            seg = x[e * step:(e + 1) * step]
            if short == "EMG":  # stored as a 1 Hz envelope in this study
                rows.append([seg.mean(), seg.std(), seg.max(), np.median(seg)])
            else:
                rows.append(spectral_features(seg, fs))
        feats[short] = add_context(np.asarray(rows, np.float32))[keep]
    return psg.name[3:5], feats, y[keep]


def main():
    files = sorted((RAW / "sleep-edfx/sleep-cassette").glob("*-PSG.edf"))
    with ProcessPoolExecutor(max_workers=3) as pool:
        data = list(pool.map(load, files))
    y = np.concatenate([d[2] for d in data])
    groups = np.concatenate([[d[0]] * len(d[2]) for d in data])
    X = {c: np.vstack([d[1][c] for d in data]) for c in CHANNELS}
    out = [f"Sleep-EDF cassette subset: {len(files)} nights, {len(set(groups))} subjects, {len(y)} epochs",
           "stage counts: " + ", ".join(f"{s} {int((y == i).sum())}" for i, s in enumerate(STAGES)),
           "", "Channel subsets (subject-wise 10-fold, LightGBM)",
           "channels            accuracy  macro-F1  kappa"]
    best = None
    for subset in SUBSETS:
        P = cross_predict(np.hstack([X[c] for c in subset]), y, groups)
        pred = P.argmax(1)
        out.append(f"{'+'.join(subset):20s}{accuracy_score(y, pred):.3f}     "
                   f"{f1_score(y, pred, average='macro'):.3f}     {cohen_kappa_score(y, pred):.3f}")
        print(out[-1], flush=True)
        if subset == ("Fpz", "EOG"):
            best = P
    pred, conf = best.argmax(1), best.max(1)
    correct = pred == y
    order = np.argsort(conf, kind="stable")  # least confident first
    out += ["", "Deferral, Fpz+EOG: the expert rescoring is assumed to equal the reference label",
            "share reviewed   accuracy (low confidence first)   accuracy (random epochs)   errors caught"]
    for share in (0.0, 0.05, 0.10, 0.20, 0.30):
        k = int(share * len(y))
        fixed = correct.copy()
        fixed[order[:k]] = True
        random = correct.mean() + share * (1 - correct.mean())
        caught = (~correct[order[:k]]).sum() / (~correct).sum()
        out.append(f"{share:>8.0%}         {fixed.mean():.3f}                             "
                   f"{random:.3f}                      {caught:.0%}")
    per = np.array([accuracy_score(y[groups == g], pred[groups == g]) for g in np.unique(groups)])
    out += ["", f"per-subject accuracy: min {per.min():.3f}, median {np.median(per):.3f}, max {per.max():.3f}"]
    np.savez_compressed(RES.parent / "data/sleepedf_features.npz", X=X["Fpz"], y=y, groups=groups)
    (RES / "sleepedf.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
