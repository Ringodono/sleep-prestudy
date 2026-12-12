"""Figures for the final report (docs/final_report/fig/). Run from the repo root:
.venv\\Scripts\\python.exe -I docs/final_report/make_figures.py"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/final_report/fig"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, ORANGE, GREY, LIGHT = "#1F3A5F", "#2A7F83", "#E67E22", "#6B7280", "#EEF2F6"
plt.rcParams.update({"font.family": "Calibri", "font.size": 9, "axes.edgecolor": GREY, "axes.labelcolor": "#222",
                     "xtick.color": "#333", "ytick.color": "#333", "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ------------------------------------------------------------------ Figure 1: system block diagram
def block_diagram():
    fig, ax = plt.subplots(figsize=(9.6, 4.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 46); ax.axis("off")
    own = {"SE (Erin)": TEAL, "SE (Ömer)": ORANGE, "IE / BME / MBG": NAVY}

    def box(x, y, w, h, title, sub, colour, dashed=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", lw=1.4,
                                    ec=colour, fc="white", ls="--" if dashed else "-"))
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=9, weight="bold", color=colour)
        ax.text(x + w / 2, y + (h - 4.2) / 2, sub, ha="center", va="center", fontsize=7.4, color="#333", linespacing=1.15)

    def arrow(x0, y0, x1, y1, dashed=False, label=None):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=10, lw=1.1,
                                     color=GREY, ls="--" if dashed else "-"))
        if label:
            ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 1.4, label, ha="center", fontsize=6.8, color=GREY, style="italic")

    y, h, w = 25, 13, 12.2
    xs = [1, 15.4, 29.8, 44.2, 58.6, 73.0, 87.4]
    blocks = [("F1 Load + check", "EDF reader,\nquality gate\n(R10)", TEAL), ("F2 Features", "30 s epochs,\nspectral features\nEEG + EOG", TEAL),
              ("Window", "lights-off to last\npredicted sleep\n+ 30 min", TEAL), ("F3 Stager", "LightGBM (night-\nnormalised) + YASA,\nP(W,N1,N2,N3,REM)", TEAL),
              ("F4 Metrics", "TST, SE, SOL,\nWASO, REM %,\nN3 % (AASM)", TEAL), ("F6–F7 Trust", "90% range, label,\nhard-night flag,\ncomparison", TEAL),
              ("JSON report", "versioned\nschema 0.1", TEAL)]
    for (t, s, c), x in zip(blocks, xs):
        box(x, y, w, h, t, s, c)
    for x0, x1 in zip(xs[:-1], xs[1:]):
        arrow(x0 + w + 0.3, y + h / 2, x1 - 0.3, y + h / 2)
    box(73.0, 3, 26.6, 13, "F8 Streamlit page", "reading layer + report card,\nhypnogram, comparison,\n'no report' screen", ORANGE)
    arrow(93.5, y - 0.3, 88, 16.3)
    box(1, 3, 40, 13, "F9 Validation workbench (offline)", "public data: Sleep-EDF, UCDDB, DOD-H (development);\nDOD-O, HMC (independent tests); nested CV,\nfreeze → plan → blind → score", TEAL, dashed=True)
    box(44.2, 3, 26.6, 13, "Rules and wording", "frozen rules v3 (IE), label texts,\ndefinitions (BME), drug\nhypotheses (MBG)", NAVY, dashed=True)
    arrow(30, 16.3, 48, y - 0.3, dashed=True, label="half-widths, thresholds")
    arrow(60, 16.3, 79, y - 0.3, dashed=True, label="rules, texts")
    ax.text(1, 43.5, "EDF night (one EEG + one EOG channel, lights-off time)", fontsize=8, color="#333")
    arrow(6, 42.3, 6, y + h + 0.3)
    for i, (k, c) in enumerate(own.items()):
        ax.add_patch(FancyBboxPatch((63 + i * 12.5, 42.2), 1.6, 1.6, boxstyle="square,pad=0", fc=c, ec=c))
        ax.text(65.2 + i * 12.5, 43, k, fontsize=7.2, va="center", color="#333")
    save(fig, "fig1_architecture.png")


# ------------------------------------------------------------------ Figure: Bland-Altman TST on the two independent tests
def bland_altman():
    P = pd.read_csv(ROOT / "results/per_night_v3.csv")
    d = P[(P.dataset == "dodo") & (P.variant == "v3") & (P.metric == "TST")]
    H = pd.read_csv(ROOT / "results/hmc/score_nights_v3.csv")
    H = H[~H.excluded.astype(bool)]
    sets = [("DOD-O, 55 apnoea patients (5 scorers)", d.estimate.to_numpy(), d.expert.to_numpy()),
            ("HMC, 151 patients, new hospital", H.est_TST.to_numpy(float), H.true_TST.to_numpy(float))]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4))
    for ax, (title, est, exp) in zip(axes, sets):
        m, e = (est + exp) / 2, est - exp
        b, s = e.mean(), e.std(ddof=1)
        ax.axhspan(-10, 10, color="#DFF0E8", zorder=0)
        ax.scatter(m, e, s=12, color=NAVY, alpha=0.75, lw=0, zorder=3)
        x0, x1 = m.min() - 15, m.max() + 15
        ax.set_xlim(x0, x1 + 0.28 * (x1 - x0))  # room for the line labels on the right
        for v, ls, lab in ((b, "-", f"bias {b:+.1f}"), (b + 1.96 * s, "--", f"upper limit {b + 1.96 * s:+.0f}"),
                           (b - 1.96 * s, "--", f"lower limit {b - 1.96 * s:+.0f}")):
            ax.plot([x0, x1], [v, v], color=ORANGE if ls == "-" else GREY, ls=ls, lw=1.1, zorder=2)
            ax.text(x1 + 0.02 * (x1 - x0), v, lab, fontsize=7.2, va="center", color=ORANGE if ls == "-" else GREY)
        ax.axhline(0, color="#999", lw=0.6)
        ax.set_title(title, fontsize=9, color=NAVY, loc="left")
        ax.set_xlabel("Mean of tool and expert TST (min)")
    axes[0].set_ylabel("Tool − expert TST (min)")
    for ax in axes:
        ax.text(0.99, 0.02, "green band: C1 bias target ±10 min", transform=ax.transAxes, fontsize=7, color=TEAL, ha="right")
    save(fig, "fig_bland_altman_tst.png")


# ------------------------------------------------------------------ Figure: TST bias by dataset
def bias_by_dataset():
    P = pd.read_csv(ROOT / "results/per_night_v3.csv")
    H = pd.read_csv(ROOT / "results/hmc/score_nights_v3.csv")
    rows = []
    for ds, lab in (("sleepedf", "Sleep-EDF\n(development)"), ("ucddb", "UCDDB\n(development)"), ("dod", "DOD-H\n(development)"),
                    ("dodo", "DOD-O\n(independent)")):
        e = P[(P.dataset == ds) & (P.variant == "v3") & (P.metric == "TST")].error
        rows.append((lab, e.mean(), 1.96 * e.std(ddof=1) / np.sqrt(len(e)), ds in ("dodo",)))
    e = H[~H.excluded.astype(bool)].err_TST.astype(float)
    rows.append(("HMC\n(independent)", e.mean(), 1.96 * e.std(ddof=1) / np.sqrt(len(e)), True))
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.axhspan(-10, 10, color="#DFF0E8", zorder=0)
    for i, (lab, m, ci, indep) in enumerate(rows):
        ax.bar(i, m, color=ORANGE if indep else NAVY, width=0.6, zorder=2)
        ax.errorbar(i, m, yerr=ci, color="#333", capsize=3, lw=1, zorder=3)
        ax.text(i + 0.33, m, f"{m:+.1f}", ha="left", va="center", fontsize=8, weight="bold", color="#222")
    ax.axhline(0, color="#999", lw=0.6)
    ax.set_xticks(range(len(rows)), [r[0] for r in rows], fontsize=8)
    ax.set_ylabel("TST bias, tool − expert (min)")
    ax.set_ylim(-28, 26)
    ax.text(len(rows) - 0.6, 10.6, "C1 target ±10 min", fontsize=7, color=TEAL, ha="right")
    save(fig, "fig_bias_by_dataset.png")


# ------------------------------------------------------------------ Figure: confusion matrix HMC
def confusion_hmc():
    t = (ROOT / "results/hmc/score.txt").read_text(encoding="utf-8")
    rows = re.findall(r"^\s+(W|N1|N2|N3|REM)\s+([\d. ]+)\s+\(n = (\d+)\)", t, re.M)[:5]
    M = np.array([[float(v) for v in r[1].split()] for r in rows])
    fig, ax = plt.subplots(figsize=(4.0, 3.3))
    ax.imshow(M, cmap="Blues", vmin=0, vmax=100)
    lab = ["W", "N1", "N2", "N3", "REM"]
    ax.set_xticks(range(5), lab); ax.set_yticks(range(5), lab)
    ax.set_xlabel("Tool"); ax.set_ylabel("Technicians (HMC)")
    for i in range(5):
        for j in range(5):
            ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=8, color="white" if M[i, j] > 55 else "#222")
    ax.spines[:].set_visible(False)
    save(fig, "fig_confusion_hmc.png")


# ------------------------------------------------------------------ Figure: local calibration, nights needed
def calibration_k():
    t = (ROOT / "results/v3_calibration_k.txt").read_text(encoding="utf-8")
    block = t.split("## dodo")[1].split("##")[0]
    ks, c1, c4 = [], [], []
    for line in block.splitlines():
        m = re.match(r"^(\d+)\s+(\d+)%\s+(\d+)%\s+(\d+)%", line)
        if m:
            ks.append(int(m[1])); c1.append(int(m[2])); c4.append(int(m[4]))
    h = (ROOT / "results/hmc/score.txt").read_text(encoding="utf-8")
    hk = {int(k): (int(a), int(c)) for k, a, c in re.findall(r"k = (\d+) \(1000 splits.*?\nTST .*?C1\s+(\d+)%\s+C3\s+\d+%\s+C4\s+(\d+)%", h, re.S)}
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.plot(ks, c1, "-o", color=NAVY, ms=4, label="DOD-O, C1 (exploratory)")
    ax.plot(ks, c4, "--o", color=NAVY, ms=4, alpha=0.6, label="DOD-O, C4 (exploratory)")
    ax.plot(list(hk), [v[0] for v in hk.values()], "s", color=ORANGE, ms=7, label="HMC, C1 (planned in advance)")
    ax.plot(list(hk), [v[1] for v in hk.values()], "D", color=ORANGE, ms=6, alpha=0.6, label="HMC, C4 (planned in advance)")
    ax.set_xlabel("Locally scored nights used for calibration (k)")
    ax.set_ylabel("Share of random draws passing (%)")
    ax.set_ylim(30, 102); ax.set_xticks([3, 5, 10, 15, 20])
    ax.legend(fontsize=7.4, frameon=False, loc="lower right")
    save(fig, "fig_calibration_k.png")


if __name__ == "__main__":
    block_diagram(); bland_altman(); bias_by_dataset(); confusion_hmc(); calibration_k()
