"""Expert disagreement on DOD-H (five scorers) and how the v2 model's uncertainty relates to it.

Night level: each metric from each of the five scorers (same analysis window as the product);
spread between scorers (SD, max-min) and whether the tool's value lies inside the scorers' range.
Epoch level: the five scorers give a soft label per epoch (share of scorers per stage, Fiorillo et al.
2022; hypnodensity, Bakker et al. 2023). Compared with the v2 probabilities: Brier score, and whether
the model is unsure where experts disagree (Spearman of entropies; calibration of the model's top
probability against the share of scorers who chose the same stage). Night level: does mean model
entropy track mean expert entropy? Exploratory, descriptive.
Run: .venv/bin/python src/dod_human_uncertainty.py
"""
import pickle
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.metrics import NAMES, change_estimate, hard  # noqa: E402
from sleeprc.rules_v2 import HALF_WIDTH  # noqa: E402


def entropy(P):
    return -(P * np.log(P + 1e-12)).sum(1)


def main():
    N = [n for n in pickle.loads((ROOT / "data/external_nights.pkl").read_bytes()) if n["dataset"] == "dod"]
    lines = [f"DOD-H, {len(N)} nights, five scorers; model = v2 stager (uncorrected soft estimate unless stated)", ""]
    # night level
    lines += ["## Night level: spread between the five scorers", "metric  scorer SD (median)  scorer max-min (median)  "
              "tool inside scorers' min-max   v2 half-width"]
    for k in NAMES:
        sds, rng, inside = [], [], []
        for n in N:
            vals = np.array([hard(s[s >= 0])[k] for s in n["scorers"]])
            sds.append(vals.std(ddof=1)); rng.append(vals.max() - vals.min())
            t = change_estimate(n["P_v2"])[k]
            inside.append(vals.min() <= t <= vals.max())
        lines.append(f"{k:6s}  {np.median(sds):8.1f}             {np.median(rng):8.1f}                  "
                     f"{np.mean(inside):5.0%}                        ±{HALF_WIDTH[k]}")
    # epoch level
    p_all, q_all, h_model, h_exp, top, share, brier_m, brier_h = [], [], [], [], [], [], [], []
    night_m, night_e = [], []
    for n in N:
        S = n["scorers"]
        ok = (S >= 0).all(0)
        Q = np.zeros((ok.sum(), 5))
        for s in S[:, ok]:
            Q[np.arange(ok.sum()), s] += 1
        Q /= S.shape[0]
        P = n["P_v2"][ok]
        brier_m.append(((P - Q) ** 2).sum(1))
        for i in range(S.shape[0]):  # one scorer as a one-hot "model" vs the other four
            Qo = np.zeros_like(Q)
            for j in range(S.shape[0]):
                if j != i:
                    Qo[np.arange(ok.sum()), S[j, ok]] += 1
            Qo /= S.shape[0] - 1
            oh = np.eye(5)[S[i, ok]]
            brier_h.append(((oh - Qo) ** 2).sum(1))
        hm, he = entropy(P), entropy(Q)
        h_model.append(hm); h_exp.append(he)
        top.append(P.max(1)); share.append(Q[np.arange(len(Q)), P.argmax(1)])
        night_m.append(hm.mean()); night_e.append(he.mean())
    hm, he = np.concatenate(h_model), np.concatenate(h_exp)
    top, share = np.concatenate(top), np.concatenate(share)
    lines += ["", "## Epoch level",
              f"epochs scored by all five: {len(hm)}; experts unanimous on {np.mean(he < 1e-9):.0%} of them",
              f"Brier score against the soft expert label: v2 {np.concatenate(brier_m).mean():.3f}; "
              f"a single scorer (one-hot) against the other four {np.concatenate(brier_h).mean():.3f}",
              f"model entropy vs expert entropy, Spearman rho = {spearmanr(hm, he)[0]:.2f}",
              f"model is unsure (entropy above its median): experts unanimous on {np.mean(he[hm > np.median(hm)] < 1e-9):.0%} "
              f"of those epochs vs {np.mean(he[hm <= np.median(hm)] < 1e-9):.0%} when the model is sure",
              "calibration: model top probability -> share of scorers choosing the model's stage"]
    for lo, hi in ((0, .5), (.5, .7), (.7, .9), (.9, 1.01)):
        m = (top >= lo) & (top < hi)
        lines.append(f"   {lo:.1f}-{min(hi, 1):.1f}: {m.mean():5.0%} of epochs, mean top prob {top[m].mean():.2f}, "
                     f"mean scorer share {share[m].mean():.2f}")
    r = spearmanr(night_m, night_e)
    lines += ["", f"## Night level uncertainty: mean model entropy vs mean expert entropy over {len(N)} nights: "
                  f"Spearman rho = {r[0]:.2f} (p = {r[1]:.3f})"]
    (ROOT / "results/dod_human_uncertainty.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
