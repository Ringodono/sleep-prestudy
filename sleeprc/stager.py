"""Stager interface and the default stager.

A stager turns a Recording into per-epoch probabilities of the five stages
STAGES = W, N1, N2, N3, REM (array of shape (n_epochs, 5), rows sum to 1).
The trust layer only sees these probabilities, so any stager that satisfies
this interface (the team's model now, YASA if it passes the Week 10 test)
can be plugged in without changing the rules.
"""
from pathlib import Path
from typing import Protocol

import numpy as np

from .features import channel_features

STAGES = ["W", "N1", "N2", "N3", "REM"]
MODELS = Path(__file__).resolve().parent.parent / "models"


class Stager(Protocol):
    name: str
    channels: tuple  # EDF channel labels the stager reads

    def predict_proba(self, recording) -> np.ndarray: ...


class LightGBMStager:
    """Pilot-tested model: LightGBM on spectral features of one EEG and one EOG channel."""

    name = "team-lightgbm-eeg-eog-v1"

    def __init__(self, eeg="EEG Fpz-Cz", eog="EOG horizontal", model_file=MODELS / "lgbm_eeg_eog_v1.txt"):
        import lightgbm as lgb
        self.channels = (eeg, eog)
        self.booster = lgb.Booster(model_file=str(model_file))

    def predict_proba(self, recording):
        n = recording.n_epochs(self.channels[0])
        X = np.hstack([channel_features(*recording.signals[c], n) for c in self.channels])
        return self.booster.predict(X)
