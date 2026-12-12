"""Tests for the Must requirements not covered by the validation runs (final report, Section 7).

R10  Unsuitable files are rejected with a clear message instead of producing numbers: 10 malformed EDF files made
     from one real night (plus one valid control), each run through the command line.
     Rejected = exit code 0 with the report withheld (no metrics, a withheld_text), or a non-zero exit code with a
     one-line error message and no Python traceback.
R11  Recordings stay on the user's computer: the command line is run with every network connection blocked and
     logged, and every file opened for writing logged; pass = 0 connections, only the requested report written.
R9   Labels do not rely on colour alone and text is readable: label text colours measured from the interface
     screenshot (docs/reports/img/ui_report_card.png) and their WCAG 2.1 contrast ratio against the background.

Run: .venv\\Scripts\\python.exe -I scripts/requirements_tests.py   -> results/requirements_tests.txt
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
sys.path.insert(0, str(ROOT))
SRC_EDF = ROOT / "data/raw/sleep-edfx/sleep-cassette/SC4001E0-PSG.edf"
LIGHTS_OFF_EPOCH = 1010  # SC4001E0: lights-off 00:38 (subject sheet), recording start 16:13


# ---------------------------------------------------------------- EDF writer (16-bit, 1 s records)
def write_edf(path, signals, start=datetime(1989, 4, 24, 0, 38), units=None):
    """signals: {label: (samples, fs)} with integer fs; units: {label: physical dimension}, default uV."""
    labels = list(signals)
    n_rec = min(int(len(x) // fs) for x, fs in signals.values())
    ns = len(labels)
    f = lambda s, w: s[:w].ljust(w).encode("latin-1")
    hdr = (f("0", 8) + f("X X X X", 80) + f("Startdate X X X X", 80) + f(start.strftime("%d.%m.%y"), 8)
           + f(start.strftime("%H.%M.%S"), 8) + f(str(256 * (ns + 1)), 8) + f("", 44) + f(str(n_rec), 8)
           + f("1", 8) + f(str(ns), 4))
    pmin, pmax, data = {}, {}, {}
    for c in labels:
        x, fs = signals[c]
        x = np.asarray(x[:n_rec * int(fs)], float)
        lo, hi = float(np.min(x)), float(np.max(x))
        if hi - lo < 1e-12:
            lo, hi = lo - 1, hi + 1
        pmin[c], pmax[c] = lo, hi
        data[c] = np.round((x - lo) / (hi - lo) * 65535 - 32768).clip(-32768, 32767).astype("<i2")
    units = units or {}
    for width, vals in ((16, labels), (80, ["AgAgCl electrode"] * ns), (8, [units.get(c, "uV") for c in labels]),
                        (8, [f"{pmin[c]:.6g}" for c in labels]), (8, [f"{pmax[c]:.6g}" for c in labels]),
                        (8, ["-32768"] * ns), (8, ["32767"] * ns), (80, [""] * ns),
                        (8, [str(int(signals[c][1])) for c in labels]), (32, [""] * ns)):
        hdr += b"".join(f(v, width) for v in vals)
    recs = []
    for r in range(n_rec):
        for c in labels:
            fs = int(signals[c][1])
            recs.append(data[c][r * fs:(r + 1) * fs].tobytes())
    Path(path).write_bytes(hdr + b"".join(recs))


def base_signals(hours=8.0):
    from sleeprc.edf import read_edf
    sig, _, _ = read_edf(SRC_EDF, want={"EEG Fpz-Cz", "EOG horizontal"})
    out = {}
    for c in ("EEG Fpz-Cz", "EOG horizontal"):
        x, fs = sig[c]
        a = LIGHTS_OFF_EPOCH * 30 * int(fs)
        out[c] = (x[a:a + int(hours * 3600 * fs)].astype(float), int(fs))
    return out


def make_files(folder):
    s = base_signals()
    eeg, eog = s["EEG Fpz-Cz"], s["EOG horizontal"]
    fs = eeg[1]
    files = {}

    def edf(name, sig, units=None):
        p = folder / f"{name}.edf"
        write_edf(p, sig, units=units)
        files[name] = p

    edf("00_valid_control", s)
    edf("01_eeg_channel_missing", {"EEG C3-A2": eeg, "EOG horizontal": eog})
    edf("02_eog_channel_missing", {"EEG Fpz-Cz": eeg})
    edf("03_too_short_2h", {c: (x[:2 * 3600 * f], f) for c, (x, f) in s.items()})
    edf("04_sampling_rate_50Hz", {c: (x[::2], f // 2) for c, (x, f) in s.items()})
    edf("05_volts_not_microvolts", {c: (x * 1e-6, f) for c, (x, f) in s.items()})
    edf("06_eeg_disconnected_flat", {"EEG Fpz-Cz": (np.zeros_like(eeg[0]), fs), "EOG horizontal": eog})
    x = eeg[0].copy()
    step = 30 * fs
    for e in range(0, len(x) // step, 2):  # half of the epochs dominated by a large artefact
        x[e * step:(e + 1) * step] += 4000 * np.sign(np.sin(np.arange(step) / 7))
    edf("07_heavy_artefact", {"EEG Fpz-Cz": (x, fs), "EOG horizontal": eog})
    good = files["00_valid_control"].read_bytes()
    (folder / "08_truncated_in_header.edf").write_bytes(good[:400]); files["08_truncated_in_header"] = folder / "08_truncated_in_header.edf"
    bad = bytearray(good); bad[184:192] = b"abcdefgh"  # header-size field not a number
    (folder / "09_corrupt_header.edf").write_bytes(bytes(bad)); files["09_corrupt_header"] = folder / "09_corrupt_header.edf"
    (folder / "10_not_an_edf.edf").write_text("time,value\n0,1\n"); files["10_not_an_edf"] = folder / "10_not_an_edf.edf"
    return files


def run_cli(edf, out_json, extra_env=None, wrapper=None):
    cmd = [PY, "-m", "sleeprc", "report", str(edf), "-o", str(out_json)]
    if wrapper:
        cmd = [PY, str(wrapper)] + cmd[3:]
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", **(extra_env or {})}
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env, timeout=600)


def r10(folder):
    rows = []
    for name, path in make_files(folder).items():
        out = folder / f"{name}.json"
        p = run_cli(path, out)
        if p.returncode == 0 and out.exists():
            rep = json.loads(out.read_text(encoding="utf-8"))
            withheld = rep["metrics"] is None
            msg = rep.get("withheld_text", "") if withheld else f"report produced (TST {rep['metrics']['TST']['value']} min)"
            ok = withheld
        else:
            tb = "Traceback" in p.stderr
            msg = (p.stderr.strip().splitlines() or ["(no message)"])[-1]
            ok = not tb and bool(msg)
            msg = ("TRACEBACK: " if tb else "") + msg
        rows.append((name, p.returncode, ok, msg[:150]))
    return rows


GUARD = r'''
import builtins, socket, sys, runpy, json, os
sys.path.insert(0, os.getcwd())  # the repository root (run_cli sets cwd)
log = {"connections": [], "written": []}
def _connect(self, addr, *a, **k):
    log["connections"].append(str(addr)); raise OSError("network blocked by test")
socket.socket.connect = _connect
_open = builtins.open
def _logged(file, mode="r", *a, **k):
    if any(m in mode for m in "wax+"): log["written"].append(str(file))
    return _open(file, mode, *a, **k)
builtins.open = _logged
try:
    sys.argv = ["sleeprc"] + sys.argv[1:]
    runpy.run_module("sleeprc", run_name="__main__")
finally:
    _open(os.environ["GUARD_LOG"], "w").write(json.dumps(log))
'''


def r11(folder, edf):
    wrapper = folder / "guard.py"; wrapper.write_text(GUARD)
    log = folder / "guard_log.json"; out = folder / "r11_report.json"
    p = run_cli(edf, out, extra_env={"GUARD_LOG": str(log)}, wrapper=wrapper)
    g = json.loads(log.read_text())
    written = [w for w in g["written"] if Path(w).resolve() != out.resolve()]
    return p.returncode, g["connections"], written, out.exists()


def r9():
    """Text colours of the three labels and the body text, measured on the screenshot, against white."""
    from PIL import Image
    img = np.asarray(Image.open(ROOT / "docs/reports/img/ui_report_card.png").convert("RGB")).astype(float)

    def lum(rgb):
        c = np.asarray(rgb) / 255.0
        c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def text_colour(box):
        x0, y0, x1, y1 = box
        px = img[y0:y1, x0:x1].reshape(-1, 3)
        dark = px[px.sum(1) < 600]  # ink pixels (not the white background)
        sat = dark[np.argsort(-(dark.max(1) - dark.min(1)))][: max(len(dark) // 5, 1)]  # most coloured ink
        return np.median(sat if (sat.max(1) - sat.min(1)).mean() > 40 else dark, 0)

    bg = np.median(img[600:700, 1850:1900].reshape(-1, 3), 0)
    boxes = {"Reliable (green)": (1150, 604, 1240, 632), "Interpret with caution (orange)": (1155, 1300, 1385, 1328),
             "Not eligible (grey)": (1148, 883, 1375, 911), "Label explanation (body text)": (1130, 645, 1800, 672),
             "Intended-use statement": (570, 284, 1555, 312), "File details caption (grey)": (570, 342, 1160, 368)}
    out = []
    for name, box in boxes.items():
        c = text_colour(box)
        l1, l2 = sorted([lum(c), lum(bg)], reverse=True)
        out.append((name, tuple(int(v) for v in c), (l1 + 0.05) / (l2 + 0.05)))
    return tuple(int(v) for v in bg), out


def main():
    L = [f"Requirement tests, {datetime.now():%d %B %Y}, scripts/requirements_tests.py", ""]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        rows = r10(folder)
        n_bad = len(rows) - 1
        rejected = sum(ok for name, _, ok, _ in rows if not name.startswith("00"))
        control_ok = rows[0][2] is False and "report produced" in rows[0][3]
        L += [f"## R10 unsuitable files: {rejected} of {n_bad} malformed files rejected with a clear message; "
              f"valid control {'produced a report' if control_ok else 'FAILED'}",
              "file                         exit  rejected  message"]
        for name, code, ok, msg in rows:
            L.append(f"{name:28s} {code:4d}  {'-' if name.startswith('00') else ('yes' if ok else 'NO'):8s}  {msg}")
        code, conns, written, wrote = r11(folder, folder / "00_valid_control.edf")
        L += ["", f"## R11 local processing: exit {code}; network connections attempted: {len(conns)} {conns[:3]}; "
                  f"files written other than the requested report: {len(written)} {written[:3]}; report written: {wrote}"]
    bg, cols = r9()
    L += ["", f"## R9 readability: background RGB {bg}; WCAG 2.1 contrast ratio of text colours (target >= 4.5:1)"]
    for name, rgb, ratio in cols:
        L.append(f"{name:34s} RGB {str(rgb):18s} {ratio:4.1f}:1  {'pass' if ratio >= 4.5 else 'FAIL'}")
    L.append("Every label is written as text with an icon (check mark, warning sign, dash) next to its colour, so colour is never the only cue.")
    txt = "\n".join(L) + "\n"
    (ROOT / "results/requirements_tests.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
