"""Build the JSON report (schema draft v0, to be agreed with the interface).

Texts are placeholders taken from the proposal's worked example; the final
wording comes from the BME wording sheet (docs/wording/) and is checked against C8.
"""
from datetime import datetime

import numpy as np

from . import __version__
from .compare import compare
from .correction import Correction
from .edf import EPOCH
from .labels import CAUTION, NOT_ELIGIBLE, RELIABLE, label
from .metrics import NAMES, UNITS, change_estimate, hard, soft, summaries
from .ranges import interval
from .rules import COHORT_REFERENCE_SOURCE, RULES_VERSION, TRAILING_WAKE_EPOCHS, WITHIN_SD

SCHEMA_VERSION = "0.1"
CALIBRATED_STAGER = "team-lightgbm-eeg-eog-v1"  # the stager the frozen rules were derived on


def _fmt(metric, v):
    if UNITS[metric] == "min":
        return f"{v:.0f} min"
    return f"{v:.1f} points"


def label_text(metric, lab):
    hw, sd = interval(metric, 0)[2], WITHIN_SD[metric]
    if lab == RELIABLE:
        return (f"reliable: error range ±{_fmt(metric, hw)} is smaller than typical "
                f"night-to-night change ±{_fmt(metric, sd)}")
    if lab == CAUTION:
        return (f"interpret with caution: error range ±{_fmt(metric, hw)} is larger than typical "
                f"night-to-night change ±{_fmt(metric, sd)}")
    return ("not eligible for a label: typical night-to-night change in the reference group "
            f"(±{_fmt(metric, sd)}) is as large as the metric itself")


NOT_VALIDATED_TEXT = "Individual change interpretation has not been validated for this metric."


def analysis_window(P, start_epoch=0, end_epoch=None):
    """Window = lights-off (or recording start) to lights-on, or 30 min after the last sleep epoch."""
    if end_epoch is None:
        sleep = np.flatnonzero(P[start_epoch:].argmax(1) > 0)
        end_epoch = (start_epoch + sleep[-1] + 1 + TRAILING_WAKE_EPOCHS) if len(sleep) else len(P)
    return int(start_epoch), int(min(end_epoch, len(P)))


def night(recording, stager, lights_off=None, lights_on=None, correction=None):
    """Run the stager and the trust layer on one recording. Returns (report dict, internals)."""
    correction = correction or Correction()
    P_all = stager.predict_proba(recording)
    a = recording.epoch_at(lights_off) if lights_off else 0
    b = recording.epoch_at(lights_on) if lights_on else None
    a, b = analysis_window(P_all, a, b)
    P = P_all[a:b]
    am, sf, summ = hard(P.argmax(1)), soft(P), summaries(P)
    est = correction.apply(am, sf, summ)
    metrics = {}
    for k in NAMES:
        lo, hi, hw = interval(k, est[k])
        lab = label(k)
        metrics[k] = dict(value=round(est[k], 1), unit=UNITS[k], range90=[round(lo, 1), round(hi, 1)],
                          half_width=hw, within_person_sd=WITHIN_SD[k], label=lab, label_text=label_text(k, lab))
    t0 = recording.start
    rep = dict(
        schema_version=SCHEMA_VERSION, rules_version=RULES_VERSION, library_version=__version__,
        created=datetime.now().isoformat(timespec="seconds"),
        input=dict(file=recording.path, recording_start=t0.isoformat(), channels=list(stager.channels)),
        stager=stager.name,
        window=dict(start_epoch=a, end_epoch=b, minutes=(b - a) * EPOCH / 60,
                    lights_off_given=bool(lights_off), lights_on_given=bool(lights_on)),
        warnings=([] if lights_off else [
            "No lights-off time given: the window starts at the beginning of the recording, so SOL, SE "
            "and WASO include any wake before bedtime. The ranges were calibrated on lights-off windows."])
        + ([] if stager.name == CALIBRATED_STAGER else [
            f"Ranges, corrections and labels were calibrated for {CALIBRATED_STAGER}, not for {stager.name}; "
            "they do not apply to this report."]),
        hypnogram=[int(s) for s in P.argmax(1)],
        metrics=metrics,
    )
    return rep, dict(P=P, change_estimate=change_estimate(P))


def comparison(rep_a, int_a, rep_b, int_b):
    """Two-night report: night B minus night A."""
    out = compare(int_a["change_estimate"], int_b["change_estimate"])
    for k, item in out.items():
        if not item["validated"]:
            item["text"] = NOT_VALIDATED_TEXT
            item["cohort_reference"]["source"] = COHORT_REFERENCE_SOURCE
    return dict(schema_version=SCHEMA_VERSION, rules_version=RULES_VERSION,
                night_a=rep_a, night_b=rep_b, change=out)
