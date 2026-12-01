"""Apple Watch set (sleep-accel): wake/NREM/REM from motion and heart rate, an
interval for total sleep time (idea 4) and abstaining on unsure epochs (idea 5).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from sklearn.metrics import accuracy_score, balanced_accuracy_score, cohen_kappa_score, recall_score

from common import RAW, RES, add_context, cross_predict

DIR = RAW / "sleep-accel"
CODE = {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}  # wake, NREM, REM; -1 is unscored


def night(subject):
    labels = np.loadtxt(DIR / f"labels/{subject}_labeled_sleep.txt")
    acc = np.loadtxt(DIR / f"motion/{subject}_acceleration.txt")
    hr = np.loadtxt(DIR / f"heart_rate/{subject}_heartrate.txt", delimiter=",")
    acc, hr = acc[np.argsort(acc[:, 0])], hr[np.argsort(hr[:, 0])]
    mag = np.linalg.norm(acc[:, 1:4], axis=1)
    step = np.abs(np.diff(mag, prepend=mag[:1]))
    during = hr[(hr[:, 0] >= 0) & (hr[:, 0] <= labels[-1, 0]), 1]
    base = np.median(during) if len(during) else np.median(hr[:, 1])
    F, y = [], []
    for t, code in labels:
        a, b = np.searchsorted(acc[:, 0], [t, t + 30])
        motion = ([mag[a:b].std(), step[a:b].mean(), step[a:b].max(), np.mean(step[a:b] > 0.02), b - a]
                  if b > a else [np.nan] * 4 + [0])
        heart = []
        for half in (60, 300):
            i, j = np.searchsorted(hr[:, 0], [t + 15 - half, t + 15 + half])
            v = hr[i:j, 1] - base
            heart += ([v.mean(), v.std(), v.min(), v.max(), j - i] if j > i else [np.nan] * 4 + [0])
        F.append(motion + heart + [t / 3600])
        y.append(CODE.get(int(code), -1))
    F, y = add_context(np.asarray(F, np.float32), k=4), np.asarray(y)
    return F[y >= 0], y[y >= 0]


def main():
    subjects = sorted(p.name.split("_")[0] for p in (DIR / "labels").glob("*_labeled_sleep.txt"))
    data = [night(s) for s in subjects]
    X = np.vstack([d[0] for d in data])
    y = np.concatenate([d[1] for d in data])
    g = np.concatenate([[i] * len(d[1]) for i, d in enumerate(data)])
    n = len(subjects)
    P = cross_predict(X, y, g, folds=n)
    pred = P.argmax(1)
    awake, said_awake = y == 0, pred == 0
    out = [f"sleep-accel: {n} people, {len(y)} scored epochs; wake {awake.mean():.1%}, "
           f"NREM {(y == 1).mean():.1%}, REM {(y == 2).mean():.1%}",
           "leave-one-person-out, LightGBM",
           f"three classes: accuracy {accuracy_score(y, pred):.3f} (always NREM: {(y == 1).mean():.3f}), "
           f"balanced accuracy {balanced_accuracy_score(y, pred):.3f}, kappa {cohen_kappa_score(y, pred):.3f}",
           f"wake detected: {recall_score(awake, said_awake):.1%}; sleep detected: "
           f"{recall_score(~awake, ~said_awake):.1%}"]
    order = np.argsort(-P.max(1), kind="stable")
    out.append("answering only the most confident epochs: " + ", ".join(
        f"{c:.0%} -> {accuracy_score(y[order[:int(c * len(y))]], pred[order[:int(c * len(y))]]):.3f}"
        for c in (1.0, 0.9, 0.7, 0.5)))
    true = np.array([(y[g == i] != 0).sum() / 2 for i in range(n)])  # minutes
    est = np.array([(1 - P[g == i, 0]).sum() / 2 for i in range(n)])
    err = est - true
    out += ["", f"total sleep time per night: mean absolute error {np.abs(err).mean():.0f} min, "
                f"bias {err.mean():+.0f} min, worst {np.abs(err).max():.0f} min",
            "interval = estimate +/- error quantile of the other people's nights",
            "target  nights covered  mean half-width (min)"]
    for target in (0.8, 0.9):
        widths = []
        for i in range(n):
            others = np.sort(np.abs(np.delete(err, i)))
            widths.append(others[min(int(np.ceil(target * (len(others) + 1))) - 1, len(others) - 1)])
        covered = np.mean(np.abs(err) <= np.array(widths))
        out.append(f"{target:.0%}     {covered:.0%}             {np.mean(widths):.0f}")
    (RES / "accel.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
