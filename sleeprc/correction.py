"""Per-night correction: ridge regression from night-level summaries (pilot 'recalibrated').

Inputs per metric: argmax-hypnogram value, soft value, mean confidence, mean entropy,
standardised with the training means and SDs. Coefficients are fitted by
scripts/train_default.py on out-of-fold probabilities and stored as JSON.
"""
import json

import numpy as np

from .metrics import NAMES
from .stager import MODELS


class Correction:
    def __init__(self, path=MODELS / "correction_v1.json"):
        self.params = json.loads(path.read_text())

    def apply(self, argmax, soft, summ):
        out = {}
        for k in NAMES:
            p = self.params[k]
            x = np.array([argmax[k], soft[k], summ["conf"], summ["entropy"]])
            z = (x - np.array(p["mean"])) / (np.array(p["sd"]) + 1e-9)
            out[k] = float(p["intercept"] + z @ np.array(p["coef"]))
        return out
