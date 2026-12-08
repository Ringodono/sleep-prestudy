"""Input quality gate: the report is withheld when the recording cannot support it.

Checks on the analysis window (per 30 s epoch and channel):
  sampling rate  >= 60 Hz (the features use bands up to 30 Hz)
  window length  >= 3 h
  units          median epoch SD of each channel between UNIT_SD bounds (catches volts / mV files)
  flat epochs    epoch SD < FLAT_SD (disconnected or saturated electrode)
  extreme epochs epoch SD > EXTREME_RATIO x the channel's median epoch SD (large artefact;
                 relative, because typical amplitude differs between people and devices)
  non-finite     any NaN or infinite sample
The night is rejected when bad epochs (flat, extreme or non-finite on any channel) exceed
MAX_BAD_FRACTION of the window. Thresholds were set on Sleep-EDF (scripts/calibrate_quality.py)
so that no cassette or telemetry night is rejected; they are input checks, not part of the
frozen measurement rules.
"""
import numpy as np

from .edf import EPOCH

MIN_FS = 60
MIN_HOURS = 3
UNIT_SD = (2.0, 300.0)       # microvolts
FLAT_SD = 0.5                # microvolts
EXTREME_RATIO = 10.0         # x median epoch SD of the channel (Sleep-EDF: 99.9th pct is about 3-4x)
MAX_BAD_FRACTION = 0.20
# typical (median) epoch SD in the 153 Sleep-EDF cassette nights, used only by rescale_to_reference
REFERENCE_SD = (13.97, 17.62)  # EEG, EOG in microvolts (results/quality_calibration.csv)


def rescale_to_reference(recording, channels):
    """For files without a physical calibration: scale each channel so that its typical epoch SD
    equals the Sleep-EDF reference. Opt-in only (it hides genuine amplitude differences); the
    report records it."""
    from .edf import Recording
    sig = dict(recording.signals)
    factors = {}
    for c, ref in zip(channels, REFERENCE_SD):
        x, fs = sig[c]
        n = int(len(x) / fs // EPOCH)
        sd, _, _ = epoch_stats(x, fs, 0, n)
        sd = sd[sd > 0]
        med = float(np.median(sd)) if len(sd) else 0.0
        factors[c] = ref / med if med > 0 else 1.0
        sig[c] = (x * factors[c], fs)
    out = Recording(recording.path, recording.start, sig)
    out.rescaled = factors
    return out


def epoch_stats(x, fs, a, b):
    step = int(round(EPOCH * fs))
    seg = x[a * step:b * step]
    seg = seg[:(len(seg) // step) * step].reshape(-1, step)
    finite = np.isfinite(seg).all(1)
    clean = np.where(np.isfinite(seg), seg, 0)
    return clean.std(1), np.ptp(clean, 1), finite


def check(recording, channels, a, b):
    reasons, per_channel = [], {}
    bad = np.zeros(max(b - a, 0), bool)
    if (b - a) * EPOCH / 3600 < MIN_HOURS:
        reasons.append(f"analysis window shorter than {MIN_HOURS} h")
    for c in channels:
        x, fs = recording.signals[c]
        if fs < MIN_FS:
            reasons.append(f"{c}: sampling rate {fs:g} Hz is below {MIN_FS} Hz")
            continue
        sd, ptp, finite = epoch_stats(x, fs, a, b)
        n = min(len(sd), len(bad))
        flat = sd[:n] < FLAT_SD
        med = float(np.median(sd[:n][~flat])) if (~flat).any() else 0.0
        extreme = sd[:n] > EXTREME_RATIO * max(med, FLAT_SD)
        bad[:n] |= flat | extreme | ~finite[:n]
        if not UNIT_SD[0] <= med <= UNIT_SD[1]:
            reasons.append(f"{c}: typical amplitude {med:.3g} µV is outside {UNIT_SD[0]:g}–{UNIT_SD[1]:g} µV "
                           "(wrong units or wrong channel?)")
        per_channel[c] = dict(median_epoch_sd_uv=round(med, 2), flat_epochs=int(flat.sum()),
                              extreme_epochs=int(extreme.sum()), nonfinite_epochs=int((~finite[:n]).sum()))
    frac = float(bad.mean()) if len(bad) else 1.0
    if frac > MAX_BAD_FRACTION:
        reasons.append(f"{frac:.0%} of epochs are flat, saturated or artefactual (limit {MAX_BAD_FRACTION:.0%})")
    return dict(passed=not reasons, reasons=reasons, bad_epoch_fraction=round(frac, 3), channels=per_channel)
