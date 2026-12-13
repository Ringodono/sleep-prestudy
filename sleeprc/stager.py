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


class YasaStager:
    """YASA (Vallat and Walker, 2021), pre-trained, through the same interface (Week 10 stretch).

    Not the default: in the Week 10 trial it did not meet C1 at least as well as the team model
    (results/stager_trial.txt). The frozen ranges and labels were calibrated on the team model,
    so a report made with this stager carries a warning.
    """

    name = "yasa-0.8.1-eeg-eog"
    min_fs = 80  # YASA rejects recordings sampled below 80 Hz

    def __init__(self, eeg="EEG Fpz-Cz", eog="EOG horizontal", age=None, male=None):
        self.channels = (eeg, eog)
        self.metadata = None if age is None or male is None else dict(age=int(age), male=bool(male))

    def predict_proba(self, recording):
        import warnings
        import mne
        import yasa
        mne.set_log_level("ERROR")
        from fractions import Fraction
        from scipy.signal import resample_poly
        n = recording.n_epochs(self.channels[0])
        fs = recording.signals[self.channels[0]][1]
        step = int(round(30 * fs))
        rows = []
        for c in self.channels:  # bring every channel to the EEG sampling rate
            x, f = recording.signals[c]
            if f != fs:
                q = Fraction(fs / f).limit_denominator(1000)
                x = resample_poly(x, q.numerator, q.denominator)
            rows.append(np.pad(x[:n * step], (0, max(0, n * step - len(x)))))
        data = np.vstack(rows) * 1e-6  # uV -> V
        raw = mne.io.RawArray(data, mne.create_info(["EEG", "EOG"], fs, ["eeg", "eog"]), verbose=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            proba = yasa.SleepStaging(raw, eeg_name="EEG", eog_name="EOG", metadata=self.metadata).predict().proba
        proba.columns = [str(c).upper() for c in proba.columns]
        return proba[["WAKE", "N1", "N2", "N3", "REM"]].to_numpy()[:n]


def night_norm(X):
    """Append the features robust-scaled within the analysed window (minus the median, divided by the IQR)."""
    med = np.median(X, 0)
    iqr = np.subtract(*np.percentile(X, [75, 25], 0))
    return np.hstack([X, (X - med) / (iqr + 1e-6)]).astype(np.float32)


class V2Stager:
    """Frozen v2 candidate (rules_v2.py): average of the night-normalised team model and YASA.

    Both parts need the analysis window (normalisation and YASA's own scaling use only the
    window), so the trust layer finds the window first and calls predict_window.
    """

    name = "v2-avg-normteam-yasa"
    min_fs = 80  # includes YASA
    needs_window = True

    def __init__(self, eeg="EEG Fpz-Cz", eog="EOG horizontal", age=None, male=None,
                 model_file=MODELS / "lgbm_eeg_eog_norm_v2.txt"):
        import lightgbm as lgb
        self.channels = (eeg, eog)
        self.booster = lgb.Booster(model_file=str(model_file))
        self.yasa = YasaStager(eeg, eog, age, male)
        self.has_metadata = self.yasa.metadata is not None

    def predict_window(self, recording, a, b):
        from .edf import Recording
        n = recording.n_epochs(self.channels[0])
        X = np.hstack([channel_features(*recording.signals[c], n) for c in self.channels])[a:b]
        p_norm = self.booster.predict(night_norm(X))
        cropped = {}
        for c in self.channels:
            x, fs = recording.signals[c]
            step = int(round(30 * fs))
            cropped[c] = (x[a * step:b * step], fs)
        p_yasa = self.yasa.predict_proba(Recording(recording.path, recording.start, cropped))
        return (p_norm + p_yasa) / 2
