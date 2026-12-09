"""Where does v3 over-estimate sleep? Epoch-level error modes (exploratory; DOD-O already scored).

Per dataset, v3 product windows, reference = expert (Sleep-EDF, UCDDB) or 5-scorer consensus (DOD-H, DOD-O),
in signal coordinates (dod_run.aligned_hypnograms):
  1. TST bias from the soft estimate (what the report shows) and from the most likely hypnogram (argmax)
  2. argmax decomposition per night: false sleep (reference wake, model sleep) and missed sleep (reference
     sleep, model wake), minutes
  3. false-sleep minutes by context: length of the reference wake bout the epoch belongs to, and position
     (before sleep onset, between first and last sleep = WASO, after the final awakening)
  4. the stage the model gives those epochs
  5. five-scorer sets: how many scorers called those epochs wake (contested vs unanimous wake)
Sleep-EDF: out-of-fold models; UCDDB, DOD-H: Sleep-EDF models (seen before); DOD-O: frozen v3 blind reports.
Run: .venv\\Scripts\\python.exe -I src/v3_error_modes.py   -> results/v3_error_modes.txt
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from sleeprc.metrics import change_estimate, hard  # noqa: E402
from v3_baseline import load_full  # noqa: E402
import dod_run as d  # noqa: E402

STAGE = ["W", "N1", "N2", "N3", "REM"]


def nights():
    """Yield (dataset, record, pred argmax, soft TST, reference, scorers or None) in the v3 window."""
    R = pickle.loads((ROOT / "data/v3/window_staged.pkl").read_bytes())
    full = {(f["subject"], f["night"]): f for f in load_full()}
    ext = {(e["dataset"], e["record"]): e for e in (pickle.loads(p.read_bytes()) for p in sorted((ROOT / "data/v3/ext_full").glob("*.pkl")))}
    for key, r in sorted(R.items(), key=lambda t: str(t[0])):
        P = (r["P_norm"] + r["P_yasa"]) / 2
        a, b = r["a"], r["b"]
        S = None
        if key[0] == "sleepedf":
            y = full[key[1:]]["y"][a:b]
        elif key[0] == "ucddb":
            y = ext[key]["y"][a:b]
        else:
            d.configure("dodh")
            H = d.aligned_hypnograms(key[1])
            y = pad(d.consensus(H), b)[a:b]
            S = np.array([pad(h, b)[a:b] for h in H.values()])
        yield key[0], str(key[1:]), P.argmax(1), change_estimate(P)["TST"], y, S
    d.configure("dodo")
    for f in sorted((ROOT / "results/dodo/C3_M2_EOG1mEOG2").glob("*_v3.json")):
        rep = json.loads(f.read_text())
        if rep["metrics"] is None:
            continue
        rid = f.stem.rsplit("_", 1)[0]
        a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
        H = d.aligned_hypnograms(rid)
        y = pad(d.consensus(H), b)[a:b]
        S = np.array([pad(h, b)[a:b] for h in H.values()])
        yield "dodo", rid, np.array(rep["hypnogram"]), rep["metrics"]["TST"]["value"], y, S


def pad(h, n):
    out = np.full(max(n, len(h)), -1)
    out[:len(h)] = h
    return out


def bout_lengths(is_wake):
    """For each epoch, the length (epochs) of the run of equal values it belongs to."""
    out = np.zeros(len(is_wake), int)
    i = 0
    while i < len(is_wake):
        j = i
        while j < len(is_wake) and is_wake[j] == is_wake[i]:
            j += 1
        out[i:j] = j - i
        i = j
    return out


def main():
    acc = {}
    for ds, rid, pred, tst_soft, y, S in nights():
        A = acc.setdefault(ds, dict(n=0, soft=[], am=[], fs=[], ms=[], bout=np.zeros(3), pos=np.zeros(3), stage=np.zeros(5),
                                   agree=np.zeros(6), agree_all=np.zeros(6), fs_night=[], waso=[]))
        n = min(len(pred), len(y)); pred, y = pred[:n], y[:n]
        m = y >= 0
        A["n"] += 1
        A["soft"].append(tst_soft - hard(y[m])["TST"])
        A["am"].append(((pred[m] > 0).sum() - (y[m] > 0).sum()) / 2)
        fs = m & (y == 0) & (pred > 0)
        A["fs"].append(fs.sum() / 2); A["ms"].append((m & (y > 0) & (pred == 0)).sum() / 2)
        bl = bout_lengths(np.where(m, y == 0, False))
        for i, (lo, hi) in enumerate(((1, 2), (3, 10), (11, 10 ** 6))):
            A["bout"][i] += (fs & (bl >= lo) & (bl <= hi)).sum() / 2
        sl = np.flatnonzero(m & (y > 0))
        if len(sl):
            idx = np.arange(n)
            A["pos"][0] += (fs & (idx < sl[0])).sum() / 2
            A["pos"][1] += (fs & (idx > sl[0]) & (idx < sl[-1])).sum() / 2
            A["pos"][2] += (fs & (idx > sl[-1])).sum() / 2
            A["waso"].append(((y[sl[0]:sl[-1] + 1] == 0).sum()) / 2)
        else:
            A["waso"].append(0.0)
        A["fs_night"].append(fs.sum() / 2)
        for s in range(1, 5):
            A["stage"][s] += (fs & (pred == s)).sum() / 2
        if S is not None:
            S = S[:, :n]
            nw = (S == 0).sum(0)
            for k in range(6):
                A["agree"][k] += (fs & (nw == k)).sum()
                A["agree_all"][k] += (m & (y == 0) & (nw == k)).sum()
    L = ["v3 error modes: where is sleep over-estimated? (exploratory; v3 product windows; DOD sets aligned)", ""]
    for ds in ("sleepedf", "ucddb", "dod", "dodo"):
        A = acc[ds]
        fs, ms = np.array(A["fs"]), np.array(A["ms"])
        L += [f"## {ds}: {A['n']} nights",
              f"TST bias: soft (reported) {np.mean(A['soft']):+.1f} min, argmax {np.mean(A['am']):+.1f} min",
              f"argmax per night: false sleep {fs.mean():.1f} min (median {np.median(fs):.1f}), missed sleep {ms.mean():.1f} min",
              "false sleep by reference wake-bout length: " + ", ".join(
                  f"{lab} {v / A['n']:.1f} min ({v / max(A['bout'].sum(), 1e-9):.0%})"
                  for lab, v in zip(("<= 1 min", "1.5-5 min", "> 5 min"), A["bout"])),
              "false sleep by position: " + ", ".join(
                  f"{lab} {v / A['n']:.1f} min ({v / max(A['pos'].sum(), 1e-9):.0%})"
                  for lab, v in zip(("before sleep onset", "WASO", "after final awakening"), A["pos"])),
              "model stage on false-sleep epochs: " + ", ".join(
                  f"{STAGE[s]} {A['stage'][s] / max(A['stage'].sum(), 1e-9):.0%}" for s in range(1, 5)),
              f"per night: false-sleep minutes vs reference WASO, Spearman rho = "
              f"{__import__('scipy.stats', fromlist=['spearmanr']).spearmanr(A['fs_night'], A['waso'])[0]:.2f}"]
        if A["agree"].sum():
            g, b_ = A["agree"], A["agree_all"]
            L.append("scorers calling it wake (3/4/5 of 5): false-sleep epochs " +
                     " / ".join(f"{g[k] / g.sum():.0%}" for k in (3, 4, 5)) +
                     "; all consensus-wake epochs " + " / ".join(f"{b_[k] / b_.sum():.0%}" for k in (3, 4, 5)))
        L.append("")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/v3_error_modes.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
