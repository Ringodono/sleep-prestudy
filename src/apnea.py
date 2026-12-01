"""Apnea-ECG: minute-by-minute apnea detection from one ECG lead (idea 2).

Compares record-wise folds with subject-wise folds. Recordings that share age,
sex, height and weight are treated as the same person.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import wfdb
from scipy.signal import welch
from sklearn.metrics import accuracy_score, recall_score, roc_auc_score

from common import RAW, RES, add_context, cross_predict

DIR = RAW / "apnea-ecg"
FS = 100


def band_powers(t, v, lo, hi):
    """VLF, LF and HF power of an unevenly sampled beat series in [lo, hi) seconds."""
    m = (t >= lo) & (t < hi)
    if m.sum() < 60:
        return [np.nan] * 4
    grid = np.arange(t[m][0], t[m][-1], 0.25)
    x = np.interp(grid, t[m], v[m])
    f, p = welch(x - x.mean(), fs=4, nperseg=min(len(x), 512))
    bands = [p[(f >= a) & (f < b)].sum() for a, b in ((0.008, 0.04), (0.04, 0.15), (0.15, 0.4))]
    return [*np.log(np.array(bands) + 1e-12), bands[1] / (bands[2] + 1e-12)]


def record(name):
    ecg = np.fromfile(DIR / f"{name}.dat", "<i2").astype(np.float32)
    beats = wfdb.rdann(str(DIR / name), "qrs").sample
    marks = wfdb.rdann(str(DIR / name), "apn")
    y = np.array([s == "A" for s in marks.symbol], int)
    amp = np.array([ecg[max(b - 5, 0):b + 10].max() - np.median(ecg[max(b - 40, 0):b + 40])
                    for b in beats])
    t = beats[1:] / FS
    rr, amp = np.diff(beats) / FS, amp[1:]
    good = (rr > 0.35) & (rr < 2.0)
    t, rr, amp = t[good], rr[good], amp[good]
    amp = amp / (np.median(amp) + 1e-9)
    F = []
    for minute in range(len(y)):
        m = (t >= minute * 60) & (t < (minute + 1) * 60)
        r, a = rr[m], amp[m]
        if len(r) < 10:
            base = [np.nan] * 8
        else:
            d = np.diff(r)
            base = [r.mean() / np.median(rr), r.std(), np.sqrt(np.mean(d ** 2)),
                    np.mean(np.abs(d) > 0.05), r.min() / r.mean(), r.max() / r.mean(),
                    a.mean(), a.std()]
        window = ((minute - 2) * 60, (minute + 3) * 60)
        F.append(base + band_powers(t, rr, *window) + band_powers(t, amp, *window))
    return add_context(np.asarray(F, np.float32)), y


def main():
    info = {}
    for line in (DIR / "additional-information.txt").read_text().splitlines():
        p = line.split()
        if len(p) == 12 and re.fullmatch(r"[abc]\d\d", p[0]):
            info[p[0]] = tuple(p[8:12])
    names = sorted(p.stem for p in DIR.glob("*.apn") if re.fullmatch(r"[abc]\d\d", p.stem))
    assert set(names) <= set(info), "metadata missing for some records"
    people = {v: i for i, v in enumerate(sorted({info[n] for n in names}))}
    data = [record(n) for n in names]
    X = np.vstack([d[0] for d in data])
    y = np.concatenate([d[1] for d in data])
    rec = np.concatenate([[i] * len(d[1]) for i, d in enumerate(data)])
    subject = np.array([people[info[names[i]]] for i in rec])
    out = [f"Apnea-ECG: {len(names)} records, {len(people)} distinct people (matched on age, sex, "
           f"height, weight), {len(y)} minutes, {y.mean():.1%} apnea",
           f"majority-class accuracy: {max(y.mean(), 1 - y.mean()):.3f}", "",
           "folds          accuracy  sensitivity  specificity  AUROC"]
    for label, groups in (("record-wise", rec), ("subject-wise", subject)):
        P = cross_predict(X, y, groups)[:, 1]
        pred = (P > 0.5).astype(int)
        out.append(f"{label:15s}{accuracy_score(y, pred):.3f}     {recall_score(y, pred):.3f}"
                   f"        {recall_score(y, pred, pos_label=0):.3f}        {roc_auc_score(y, P):.3f}")
        print(out[-1], flush=True)
    # whole-night screening with the subject-wise predictions: group a (apnea) vs c (normal)
    share = np.array([pred[rec == i].mean() for i in range(len(names))])
    truth = np.array([y[rec == i].mean() for i in range(len(names))])
    ac = [i for i, n in enumerate(names) if n[0] in "ac"]
    hit = sum((share[i] > 0.1) == (names[i][0] == "a") for i in ac)
    out += ["", f"whole night, subject-wise: group a vs c separated correctly in {hit}/{len(ac)} records "
                f"(rule: more than 10% of minutes predicted apnea)",
            f"share of apnea minutes, predicted vs true: correlation {np.corrcoef(share, truth)[0, 1]:.3f}, "
            f"mean absolute error {np.abs(share - truth).mean():.3f}"]
    (RES / "apnea.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
