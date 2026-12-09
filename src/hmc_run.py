"""New-hospital test of frozen v3 on HMC (docs/test_plan/hmc_plan.md), in two separate steps.

  blind   run v3 and v2.1 on every HMC recording WITHOUT opening the scoring files; saves the reports
          (results/hmc/<record>_<rules>.json). Channel choice from EDF header labels only.
  score   (needs the approved plan) C1, C3, C4 for v3 (primary) and v2.1 (descriptive) against the
          technicians' stages in the tool's window; epoch agreement and confusion matrix; hard-night indicator;
          site calibration k = 5 and 15 (1000 random splits). Run once.

Plan decisions implemented here: EEG C3-M2 (else C4-M1); EOG = E1-M2 minus E2-M2; physical units from the EDF
header converted to microvolts (no rescaling otherwise; the quality gate rejects implausible amplitudes);
no --lights-off (recordings start at lights off) and no --lights-on (v3 window rule); no age/sex.
Usage: .venv\\Scripts\\python.exe -I src/hmc_run.py blind | score
"""
import csv
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.edf import Recording, read_edf  # noqa: E402
from sleeprc.metrics import NAMES, hard  # noqa: E402
from sleeprc.report import Profile, night  # noqa: E402
from sleeprc.stager import V2Stager  # noqa: E402

HMC = ROOT / "data/raw/hmc-sleep-staging/recordings"
OUT = ROOT / "results/hmc"
PLAN = ROOT / "docs/test_plan/hmc_plan.md"
RULES = ("v3", "v2.1")  # first = primary
TO_UV = {"uv": 1.0, "µv": 1.0, "μv": 1.0, "mv": 1e3, "v": 1e6}


def _norm(label):
    return re.sub(r"[^a-z0-9]", "", label.lower().replace("eeg", "").replace("eog", ""))


def pick(labels, *names):
    want = [_norm(n) for n in names]
    for w in want:
        for lab in labels:
            if _norm(lab) == w:
                return lab
    return None


def header_units(path):
    """Physical dimension of each signal from the EDF header."""
    buf = Path(path).read_bytes()[:256]
    ns = int(buf[252:256].decode("latin-1"))
    hdr = Path(path).read_bytes()[:256 + 256 * ns]
    labels = [hdr[256 + i * 16:256 + (i + 1) * 16].decode("latin-1").strip() for i in range(ns)]
    off = 256 + ns * (16 + 80)
    units = [hdr[off + i * 8:off + (i + 1) * 8].decode("latin-1").strip() for i in range(ns)]
    return dict(zip(labels, units))


def load(path):
    """Recording with two channels named 'EEG' and 'EOG' (microvolts), plus the labels used."""
    units = header_units(path)
    labels = list(units)
    eeg = pick(labels, "C3-M2", "C3M2", "C3/M2") or pick(labels, "C4-M1", "C4M1", "C4/M1")
    e1, e2 = pick(labels, "E1-M2", "E1M2", "E1/M2"), pick(labels, "E2-M2", "E2M2", "E2/M2")
    if not (eeg and e1 and e2):
        raise ValueError(f"{path}: channels not found in {labels}")
    sig, _, start = read_edf(path, want={eeg, e1, e2})
    scale = {c: TO_UV.get(units[c].lower(), 1.0) for c in (eeg, e1, e2)}
    (x, fs), (a, fa), (b, fb) = sig[eeg], sig[e1], sig[e2]
    if fa != fb:
        raise ValueError(f"{path}: E1 and E2 sampled differently")
    n = min(len(a), len(b))
    rec = Recording(str(path), start, {"EEG": (x * scale[eeg], fs), "EOG": (a[:n] * scale[e1] - b[:n] * scale[e2], fa)})
    return rec, dict(eeg=eeg, eog=f"{e1} - {e2}", units={c: units[c] for c in (eeg, e1, e2)})


def blind():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(HMC.glob("SN[0-9][0-9][0-9].edf")):
        rid = path.stem
        try:
            rec, used = load(path)
        except ValueError as e:
            rows.append(dict(record=rid, rules="-", quality=False, reasons=str(e))); print(rows[-1], flush=True); continue
        for rules in RULES:
            t = time.perf_counter()
            rep, _ = night(rec, V2Stager("EEG", "EOG"), profile=Profile(rules))
            rep["seconds"] = round(time.perf_counter() - t, 2)
            rep["channels_used"] = used
            (OUT / f"{rid}_{rules}.json").write_text(json.dumps(rep) + "\n")
            rows.append(dict(record=rid, rules=rules, quality=rep["quality"]["passed"], hours=rep["window"]["minutes"] / 60,
                             seconds=rep["seconds"], eeg=used["eeg"], units="/".join(used["units"].values()),
                             reasons="; ".join(rep["quality"]["reasons"])))
            print(rows[-1], flush=True)
    D = pd.DataFrame(rows)
    D.to_csv(OUT / "blind_summary.csv", index=False)
    print(f"\nHMC blind: {D.record.nunique()} recordings; quality passed " +
          ", ".join(f"{r} {int(D[D.rules == r].quality.sum())}" for r in RULES) +
          f"; EEG used: {D.eeg.value_counts().to_dict()}; time per night median {D.seconds.median():.1f} s")


# ---------------------------------------------------------------- score (reads the technicians' stages)
STAGE = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4, "REM": 4}


def reference(rid, n_epochs):
    """Stages per 30 s epoch from SNxxx_sleepscoring.txt (onset seconds, duration, annotation)."""
    y = np.full(n_epochs, -1)
    with open(HMC / f"{rid}_sleepscoring.txt", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, skipinitialspace=True)
        cols = {c.lower().strip(): c for c in reader.fieldnames}
        on = next(cols[c] for c in cols if "onset" in c)
        du = next(cols[c] for c in cols if "duration" in c)
        an = next(cols[c] for c in cols if "annotation" in c)
        for r in reader:
            m = re.fullmatch(r"\s*sleep stage\s+(\w+)\s*", r[an], re.I)
            if not m or m.group(1).upper() not in STAGE:
                continue
            a = int(round(float(r[on]) / 30))
            y[a:a + max(int(round(float(r[du]) / 30)), 1)] = STAGE[m.group(1).upper()]
    return y


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def score():
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    if "onaylandı" not in text.splitlines()[0]:
        sys.exit(f"refusing to score: {PLAN.relative_to(ROOT)} is not approved")
    from scipy.stats import mannwhitneyu
    from sleeprc import site
    lines = ["HMC new-hospital test (docs/test_plan/hmc_plan.md); reference = technicians' stages (AASM 2.4); primary v3"]
    for rules in RULES:
        r = Profile(rules).rules
        rows, C = [], np.zeros((5, 5), int)
        for f in sorted(OUT.glob(f"SN*_{rules}.json")):
            rid = f.stem.rsplit("_", 1)[0]
            rep = json.loads(f.read_text())
            if rep["metrics"] is None:
                rows.append(dict(record=rid, excluded=True, reasons="; ".join(rep["quality"]["reasons"]))); continue
            a, b = rep["window"]["start_epoch"], rep["window"]["end_epoch"]
            y = reference(rid, b + 10)[a:b]
            pred = np.array(rep["hypnogram"]); m = y[:len(pred)] >= 0
            for i, j in zip(y[:len(pred)][m], pred[m]):
                C[i, j] += 1
            t = hard(y[y >= 0])
            row = dict(record=rid, excluded=False, acc=float((pred[m] == y[:len(pred)][m]).mean()),
                       hard=bool(rep["night_difficulty"]["hard_night"]))
            for k in NAMES:
                mm = rep["metrics"][k]
                row[f"est_{k}"], row[f"true_{k}"] = mm["value"], t[k]
                row[f"err_{k}"] = mm["value"] - t[k]
                row[f"cov_{k}"] = mm["range90"][0] <= t[k] <= mm["range90"][1]
                row[f"lab_{k}"] = mm["label"]
            rows.append(row)
        D = pd.DataFrame(rows); U = D[~D.excluded.astype(bool)].copy()
        D.to_csv(OUT / f"score_nights_{rules}.csv", index=False)
        lines += ["", f"## {rules} ({r.RULES_VERSION}): {len(U)} nights scored, {int(D.excluded.sum())} withheld"
                      + (f" ({'; '.join(D[D.excluded.astype(bool)].reasons.unique())})" if D.excluded.any() else "")
                      + f"; epoch agreement {U.acc.mean():.3f}",
                  "metric  bias    errSD  withinSD  C1     coverage  95% CI       C3 (80-95%)  C4 (>=85% within SD, reliable only)"]
        for k in NAMES:
            e = U[f"err_{k}"].astype(float); cov = U[f"cov_{k}"].astype(bool)
            lo, hi = wilson(int(cov.sum()), len(cov))
            c1 = ("pass" if abs(e.mean()) <= dict(TST=10, SE=2)[k] and e.std(ddof=1) < r.WITHIN_SD[k] else "FAIL") if k in ("TST", "SE") else ""
            c4 = ""
            if (U[f"lab_{k}"] == "reliable").all():
                w = np.mean(np.abs(e) <= r.WITHIN_SD[k]); c4 = f"{w:.0%} {'pass' if w >= 0.85 else 'FAIL'}"
            lines.append(f"{k:6s}  {e.mean():+6.1f}  {e.std(ddof=1):6.1f}  {r.WITHIN_SD[k]:6.1f}    {c1:5s}  {cov.mean():5.0%}     "
                         f"[{lo:.0%}, {hi:.0%}]  {'pass' if 0.80 <= cov.mean() <= 0.95 else 'FAIL':11s}  {c4}")
        if rules != RULES[0]:
            continue
        lines += ["", "confusion (rows = technicians W N1 N2 N3 REM, columns = model), row %:"]
        for i, s in enumerate(["W", "N1", "N2", "N3", "REM"]):
            lines.append(f"  {s:4s} " + " ".join(f"{100 * C[i, j] / max(C[i].sum(), 1):5.1f}" for j in range(5)) + f"   (n = {C[i].sum()})")
        fl, ot = U[U.hard], U[~U.hard]
        p = lambda c: mannwhitneyu(fl[c].abs(), ot[c].abs()).pvalue if len(fl) and len(ot) else float("nan")
        lines += ["", f"## Hard-night indicator (descriptive): flagged {len(fl)}/{len(U)}",
                  f"TST |error| flagged {fl.err_TST.abs().mean():.1f} vs other {ot.err_TST.abs().mean():.1f} min (p = {p('err_TST'):.3f}); "
                  f"REM |error| {fl.err_REM.abs().mean():.1f} vs {ot.err_REM.abs().mean():.1f} (p = {p('err_REM'):.3f})"]
        nights = [({k: row[f"est_{k}"] for k in NAMES}, {k: row[f"true_{k}"] for k in NAMES}) for _, row in U.iterrows()]
        rng = np.random.default_rng(0)
        for kk in (5, 15):
            res = {m: dict(c1=[], c3=[], c4=[], bias=[], cov=[]) for m in ("TST", "SE")}
            for _ in range(1000):
                idx = rng.permutation(len(nights)); cal, test = idx[:kk], idx[kk:]
                s = site.fit([nights[i][0] for i in cal], [nights[i][1] for i in cal])
                out = [(site.apply(nights[i][0], s, r), nights[i][1]) for i in test]
                for m in ("TST", "SE"):
                    e = np.array([o[m][0] - t[m] for o, t in out]); cov = np.mean([o[m][1] <= t[m] <= o[m][2] for o, t in out])
                    res[m]["bias"].append(e.mean()); res[m]["cov"].append(cov)
                    res[m]["c1"].append(abs(e.mean()) <= dict(TST=10, SE=2)[m] and e.std(ddof=1) < r.WITHIN_SD[m])
                    res[m]["c3"].append(0.80 <= cov <= 0.95)
                    res[m]["c4"].append(np.mean(np.abs(e) <= r.WITHIN_SD[m]) >= 0.85)
            lines += ["", f"## Site calibration, k = {kk} (1000 splits; share of splits passing)"]
            for m in ("TST", "SE"):
                x = res[m]
                lines.append(f"{m:4s} bias {np.mean(x['bias']):+5.1f}  coverage {np.mean(x['cov']):4.0%}  "
                             f"C1 {np.mean(x['c1']):4.0%}  C3 {np.mean(x['c3']):4.0%}  C4 {np.mean(x['c4']):4.0%}")
    (OUT / "score.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"blind": blind, "score": score}[sys.argv[1]]()
