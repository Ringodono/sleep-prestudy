"""Idea 3a: how accurately do single-channel EEG and a wrist device measure
nightly sleep-quality metrics?

Metrics per night: total sleep time (TST), sleep efficiency (SE), sleep onset
latency (SOL), wake after sleep onset (WASO), REM % and N3 % of TST.
Window ("time in bed"): Sleep-EDF from lights-off (subject sheet) to 30 min
after the last scored sleep; Apple Watch set: the whole scored recording.
Agreement: Bland-Altman bias and 95% limits; for Sleep-EDF also the
night-to-night variation of the true metric in the same person.
Decoding variants: plain argmax; probabilities smoothed over 3 epochs; and for
the watch a wake threshold tuned on the other people (leave-one-person-out).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from common import RAW, RES, add_context, cross_predict, read_edf, read_hypnogram, spectral_features
from sleepedf import CODE

EDF = RAW / "sleep-edfx"
CH = {"EEG Fpz-Cz", "EOG horizontal"}


def start_time(psg):
    head = psg.read_bytes()[:256].decode("ascii")
    d, t = head[168:176], head[176:184]
    return datetime.strptime(d + " " + t, "%d.%m.%y %H.%M.%S")


def edf_night(psg):
    hyp = next(psg.parent.glob(psg.name[:6] + "*-Hypnogram.edf"))
    sig, _ = read_edf(psg, want=CH)
    x, fs = sig["EEG Fpz-Cz"]
    n = int(len(x) / fs // 30)
    y = np.full(n, -1)
    for onset, duration, label in read_hypnogram(hyp):
        a = int(onset // 30)
        y[a:a + int(duration // 30)] = CODE.get(label, -1)
    F = []
    for ch in ("EEG Fpz-Cz", "EOG horizontal"):
        s, f = sig[ch]
        step = int(round(30 * f))
        F.append(add_context(np.asarray([spectral_features(s[e * step:(e + 1) * step], f) for e in range(n)],
                                        np.float32)))
    subj, night = int(psg.name[3:5]), int(psg.name[5])
    sheet = pd.read_excel(EDF / "SC-subjects.xls", engine="xlrd")
    off = sheet[(sheet.subject == subj) & (sheet.night == night)].LightsOff.iloc[0]
    st = start_time(psg)
    off_dt = datetime.combine(st.date(), off)
    if off_dt < st - timedelta(hours=6):
        off_dt += timedelta(days=1)
    a = max(int((off_dt - st).total_seconds() // 30), 0)
    last = np.where(y > 0)[0][-1]
    b = min(last + 61, n)
    return subj, night, np.hstack(F)[a:b], y[a:b]


def metrics(stage, n3=True, rem=4):
    """stage: per-epoch labels (0 = wake, -1 = unscored, else sleep stages)."""
    s = np.asarray(stage)
    sleep = (s > 0)
    tib = len(s) / 2
    tst = sleep.sum() / 2
    idx = np.flatnonzero(sleep)
    if len(idx) == 0:
        return dict(TST=0, SE=0, SOL=tib, WASO=0, REM=np.nan, N3=np.nan)
    out = dict(TST=tst, SE=100 * tst / tib, SOL=idx[0] / 2,
               WASO=((s[idx[0]:idx[-1] + 1] == 0).sum()) / 2,
               REM=100 * (s == rem).sum() / max(sleep.sum(), 1))
    if n3:
        out["N3"] = 100 * (s == 3).sum() / max(sleep.sum(), 1)
    return out


def smooth(P, k=3):
    return pd.DataFrame(P).rolling(k, center=True, min_periods=1).mean().to_numpy()


def bland_altman(est, true):
    d = np.asarray(est) - np.asarray(true)
    return d.mean(), d.mean() - 1.96 * d.std(ddof=1), d.mean() + 1.96 * d.std(ddof=1), np.abs(d).mean()


def report(title, rows, names, units, extra=None):
    out = [title, "metric  true mean  bias    95% limits of agreement   mean abs error" +
           ("   night-to-night SD (same person)" if extra is not None else "")]
    for k in names:
        b, lo, hi, mae = bland_altman(rows[f"{k}_est"], rows[f"{k}_true"])
        line = (f"{k:6s}  {rows[f'{k}_true'].mean():7.1f}   {b:+6.1f}  [{lo:+6.1f}, {hi:+6.1f}] {units[k]:4s}"
                f"     {mae:5.1f}")
        if extra is not None:
            line += f"            {extra[k]:5.1f}"
        out.append(line)
    return out


def sleepedf():
    files = sorted((EDF / "sleep-cassette").glob("*-PSG.edf"))
    with ProcessPoolExecutor(3) as pool:
        nights = list(pool.map(edf_night, files))
    X = np.vstack([n[2] for n in nights])
    y = np.concatenate([n[3] for n in nights])
    g = np.concatenate([[n[0]] * len(n[3]) for n in nights])
    night_id = np.concatenate([[i] * len(n[3]) for i, n in enumerate(nights)])
    lab = y >= 0
    P = np.full((len(y), 5), np.nan)
    P[lab] = cross_predict(X[lab], y[lab], g[lab])
    names = ["TST", "SE", "SOL", "WASO", "REM", "N3"]
    units = dict(TST="min", SE="%", SOL="min", WASO="min", REM="%TST", N3="%TST")
    out = [f"Sleep-EDF: {len(nights)} nights, {len(set(g))} people; EEG Fpz-Cz + EOG, LightGBM, "
           f"subject-wise 10-fold", "unscored epochs are filled with the model's guess for the estimate "
           "and left out of the true metric", ""]
    for label, decode in (("argmax", lambda p: p), ("smoothed over 3 epochs", smooth)):
        rows = []
        for i, (subj, night, _, yy) in enumerate(nights):
            m = night_id == i
            Pi = P[m].copy()
            Pi[np.isnan(Pi).any(1)] = np.nanmean(P[m], axis=0)
            est = decode(Pi).argmax(1)
            t = metrics(yy[yy >= 0] if (yy < 0).any() else yy)
            e = metrics(est)
            rows.append({"subj": subj, "night": night, **{f"{k}_true": t[k] for k in names},
                         **{f"{k}_est": e[k] for k in names}})
        R = pd.DataFrame(rows)
        acc = (np.concatenate([decode(P[night_id == i]).argmax(1) for i in range(len(nights))])[lab]
               == y[lab]).mean()
        nn = {}
        two = R.groupby("subj").filter(lambda d: len(d) == 2)
        for k in names:
            d = two.sort_values("night").groupby("subj")[f"{k}_true"].agg(lambda v: v.iloc[1] - v.iloc[0])
            nn[k] = d.std(ddof=1) / np.sqrt(2)
        out += report(f"decoding: {label} (epoch accuracy {acc:.3f}); night-to-night SD from "
                      f"{two.subj.nunique()} people with two nights", R, names, units, nn) + [""]
    return out


def watch():
    import accel
    subjects = sorted(p.name.split("_")[0] for p in (accel.DIR / "labels").glob("*_labeled_sleep.txt"))
    data = [accel.night(s) for s in subjects]
    X = np.vstack([d[0] for d in data])
    y = np.concatenate([d[1] for d in data])
    g = np.concatenate([[i] * len(d[1]) for i, d in enumerate(data)])
    n = len(subjects)
    P = cross_predict(X, y, g, folds=n)
    names = ["TST", "SE", "SOL", "WASO", "REM"]
    units = dict(TST="min", SE="%", SOL="min", WASO="min", REM="%TST")
    out = [f"Apple Watch (sleep-accel): {n} people, one night each; motion + heart rate, LightGBM, "
           f"leave-one-person-out", ""]

    def tuned(i, Ps):
        """Wake threshold that maximises balanced accuracy (wake vs sleep) on the other people."""
        o = g != i
        best, bt = -1, 0.5
        for t in np.arange(0.05, 0.6, 0.025):
            w = Ps[o, 0] >= t
            ba = 0.5 * (w[y[o] == 0].mean() + (~w)[y[o] != 0].mean())
            if ba > best:
                best, bt = ba, t
        return bt

    variants = [("argmax", lambda i, p, Ps: p.argmax(1), False),
                ("smoothed over 3 epochs", lambda i, p, Ps: p.argmax(1), True),
                ("smoothed + tuned wake threshold", None, True)]
    for label, rule, sm in variants:
        Ps = np.vstack([smooth(P[g == i]) if sm else P[g == i] for i in range(n)])
        rows, wake_hit, sleep_hit = [], [], []
        for i in range(n):
            p = Ps[g == i]
            if rule is None:
                t = tuned(i, Ps)
                est = np.where(p[:, 0] >= t, 0, 1 + p[:, 1:].argmax(1))
            else:
                est = rule(i, p, Ps)
            yy = y[g == i]
            wake_hit += list(est[yy == 0] == 0)
            sleep_hit += list(est[yy != 0] != 0)
            tm, em = metrics(yy, n3=False, rem=2), metrics(est, n3=False, rem=2)
            rows.append({**{f"{k}_true": tm[k] for k in names}, **{f"{k}_est": em[k] for k in names}})
        out += report(f"decoding: {label} (wake caught {np.mean(wake_hit):.0%}, sleep caught "
                      f"{np.mean(sleep_hit):.0%})", pd.DataFrame(rows), names, units) + [""]
    return out


def main():
    out = sleepedf() + watch()
    (RES / "quality.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
