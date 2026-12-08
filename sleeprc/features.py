"""Epoch features used by the default stager (identical to the pilot)."""
import warnings

import numpy as np
from scipy.signal import welch
from scipy.stats import kurtosis, skew

from .edf import EPOCH

BANDS = [(0.5, 2), (2, 4), (4, 8), (8, 11), (11, 16), (16, 30)]


def spectral_features(x, fs):
    """One 30 s epoch: log total power, relative band powers, amplitude and shape."""
    f, p = welch(x, fs=fs, nperseg=int(4 * fs))
    total = p[(f >= 0.5) & (f < 30)].sum() + 1e-12
    rel = [p[(f >= a) & (f < b)].sum() / total for a, b in BANDS]
    with warnings.catch_warnings():  # flat segments (disconnected electrode) give NaN shape stats
        warnings.simplefilter("ignore", RuntimeWarning)
        sk, ku = skew(x), kurtosis(x)
    zero = np.mean(np.diff(np.signbit(x - x.mean())))
    return [np.log(total), *rel, np.std(x), sk, ku, zero, np.ptp(x)]


def add_context(F, k=2):
    """Append the features of the k previous and next epochs of the same night."""
    shifted = [F[np.clip(np.arange(len(F)) + s, 0, len(F) - 1)] for s in range(-k, k + 1)]
    return np.hstack(shifted)


def channel_features(x, fs, n):
    step = int(round(EPOCH * fs))
    rows = [spectral_features(x[e * step:(e + 1) * step], fs) for e in range(n)]
    return add_context(np.asarray(rows, np.float32))
