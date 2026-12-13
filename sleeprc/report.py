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
from .quality import check as quality_check
from .ranges import interval
from . import rules as v1
from .rules import TRAILING_WAKE_EPOCHS
from .stager import MODELS, LightGBMStager

SCHEMA_VERSION = "0.1"


def _fmt(metric, v):
    # wording from docs/wording/Label_texts_v2.docx (BME, aligned with rules v3): one decimal, "points" for %
    if UNITS[metric] == "min":
        return f"{v:.1f} min"
    return f"{v:.1f} points"


def label_text(metric, lab, r=v1, hw=None):
    hw, sd = (r.HALF_WIDTH[metric] if hw is None else hw), r.WITHIN_SD[metric]
    if lab == RELIABLE:
        return (f"reliable: error range ±{_fmt(metric, hw)} is smaller than typical "
                f"night-to-night change ±{_fmt(metric, sd)}")
    if lab == CAUTION:
        return (f"interpret with caution: error range ±{_fmt(metric, hw)} is larger than typical "
                f"night-to-night change ±{_fmt(metric, sd)}")
    return "not eligible: natural night-to-night variation in this metric is as large as the metric itself"


HARD_NIGHT_TEXT = ("Hard night: the stage probabilities are unusually uncertain on this night. On the "
                   "five-scorer test set, nights like this were also the ones where expert scorers disagreed most; "
                   "interpret the stage-based metrics (REM, N3) with extra care.")


def _difficulty(entropy, r):
    thr = getattr(r, "HARD_NIGHT_ENTROPY", None)
    if thr is None:
        return None
    hard_night = entropy > thr
    return dict(mean_entropy=round(entropy, 4), threshold=thr, hard_night=bool(hard_night),
                text=HARD_NIGHT_TEXT if hard_night else None)


NOT_VALIDATED_TEXT = "Individual change interpretation has not been validated for this metric."


def _site_k_recommended():
    from .site import K_RECOMMENDED
    return K_RECOMMENDED


def analysis_window(P, start_epoch=0, end_epoch=None):
    """Window = lights-off (or recording start) to lights-on, or 30 min after the last sleep epoch."""
    if end_epoch is None:
        sleep = np.flatnonzero(P[start_epoch:].argmax(1) > 0)
        end_epoch = (start_epoch + sleep[-1] + 1 + TRAILING_WAKE_EPOCHS) if len(sleep) else len(P)
    return int(start_epoch), int(min(end_epoch, len(P)))


class Profile:
    """A frozen rule set together with the stager and correction it was derived on."""

    def __init__(self, version="v1"):
        if version == "v1":
            self.rules, self.correction, self.stager_name = v1, Correction(MODELS / "correction_v1.json"), "team-lightgbm-eeg-eog-v1"
        elif version == "v2":
            from . import rules_v2
            self.rules, self.correction, self.stager_name = rules_v2, Correction(MODELS / "correction_v2.json"), rules_v2.STAGER
        elif version == "v2.1":
            from . import rules_v21
            self.rules, self.correction, self.stager_name = rules_v21, None, rules_v21.STAGER
        elif version == "v3":
            from . import rules_v3
            self.rules, self.correction, self.stager_name = rules_v3, None, rules_v3.STAGER
        elif version == "v3.1":
            from . import rules_v31
            self.rules, self.correction, self.stager_name = rules_v31, None, rules_v31.STAGER
        else:
            raise ValueError(version)


# 13 Dec 2026: v3.1 = v3 (whole-night window finder, v2 stager, three-dataset ranges; docs/rules/v3_default.md) with the
# group reference re-derived for v3 (sleeprc/rules_v31.py). Use "v3" to reproduce the frozen DOD-O and HMC runs exactly.
DEFAULT_RULES = "v3.1"


def night(recording, stager, lights_off=None, lights_on=None, profile=None, site_cal=None):
    """Run the stager and the trust layer on one recording. Returns (report dict, internals).
    site_cal: optional site calibration (sleeprc.site.load) from locally scored nights."""
    profile = profile or Profile(DEFAULT_RULES)
    r, correction = profile.rules, profile.correction
    # the stager's own minimum sampling rate (YASA, part of the v2/v3 stager, needs 80 Hz) is checked before staging,
    # so a low-rate recording gets a clear message instead of failing inside the stager
    min_fs = getattr(stager, "min_fs", 0)
    for c in stager.channels:
        fs = recording.signals[c][1]
        if fs < min_fs:
            raise ValueError(f"{c}: sampling rate {fs:g} Hz is below the {min_fs} Hz this stager needs")
    a = recording.epoch_at(lights_off) if lights_off else 0
    b = recording.epoch_at(lights_on) if lights_on else None
    if getattr(stager, "needs_window", False):
        # window first (v1 stager, frozen window method), then stage inside the window
        window_model = MODELS / getattr(r, "WINDOW_MODEL", "lgbm_eeg_eog_v1.txt")
        a, b = analysis_window(LightGBMStager(*stager.channels, model_file=window_model).predict_proba(recording), a, b)
        P = stager.predict_window(recording, a, b)
    else:
        P_all = stager.predict_proba(recording)
        a, b = analysis_window(P_all, a, b)
        P = P_all[a:b]
    quality = quality_check(recording, stager.channels, a, b)
    am, sf, summ = hard(P.argmax(1)), soft(P), summaries(P)
    est = change_estimate(P) if correction is None else correction.apply(am, sf, summ)
    metrics = {}
    calibrated = None
    if site_cal is not None:
        from . import site as site_mod
        calibrated = site_mod.apply(est, site_cal, r)
    for k in NAMES:
        if calibrated is None:
            v = est[k]
            lo, hi, hw = interval(k, v, r)
            lab = label(k, r)
        else:
            v, lo, hi, hw, lab = calibrated[k]
            hw = round(float(hw), 1)
        metrics[k] = dict(value=round(v, 1), unit=UNITS[k], range90=[round(lo, 1), round(hi, 1)],
                          half_width=hw, within_person_sd=r.WITHIN_SD[k], label=lab, label_text=label_text(k, lab, r, hw))
    t0 = recording.start
    rep = dict(
        schema_version=SCHEMA_VERSION, rules_version=r.RULES_VERSION, library_version=__version__,
        created=datetime.now().isoformat(timespec="seconds"),
        input=dict(file=recording.path, recording_start=t0.isoformat(), channels=list(stager.channels)),
        stager=stager.name,
        window=dict(start_epoch=a, end_epoch=b, minutes=(b - a) * EPOCH / 60,
                    lights_off_given=bool(lights_off), lights_on_given=bool(lights_on)),
        warnings=([] if lights_off else [
            "No lights-off time given: the window starts at the beginning of the recording, so SOL, SE "
            "and WASO include any wake before bedtime. The ranges were calibrated on lights-off windows."])
        + ([] if stager.name == profile.stager_name else [
            f"Ranges, corrections and labels were calibrated for {profile.stager_name}, not for {stager.name}; "
            "they do not apply to this report."])
        + ([] if not getattr(recording, "rescaled", None) else [
            "Amplitude rescaled to the Sleep-EDF reference (file has no physical calibration); factors: "
            + ", ".join(f"{c} x{f:.3g}" for c, f in recording.rescaled.items())])
        + ([] if getattr(stager, "has_metadata", True) else [
            "Age and sex not given: the v2 rules were calibrated with them, so ranges may not hold."])
        + ([] if site_cal is None else [
            f"Site calibration applied: values shifted by offsets from {site_cal['k']} locally scored nights, ranges widened "
            f"by sqrt(1 + 1/{site_cal['k']})."])
        + ([] if site_cal is None or site_cal["k"] >= _site_k_recommended() else [
            f"Site calibration uses fewer than {_site_k_recommended()} nights; in a noisy patient group the offset from "
            f"{site_cal['k']} nights can be off by about 10 minutes of total sleep time."]),
        quality=quality,
        site_calibration=None if site_cal is None else dict(k=site_cal["k"], offset=site_cal["offset"]),
        night_difficulty=_difficulty(summ["entropy"], r),
        hypnogram=[int(s) for s in P.argmax(1)] if quality["passed"] else None,
        metrics=metrics if quality["passed"] else None,
    )
    if not quality["passed"]:
        rep["withheld_text"] = ("Recording quality is insufficient for a report: " + "; ".join(quality["reasons"]) + ".")
    return rep, dict(P=P, change_estimate=change_estimate(P), rules=r)


def comparison(rep_a, int_a, rep_b, int_b):
    """Two-night report: night B minus night A."""
    r = int_a["rules"]
    if rep_a["metrics"] is None or rep_b["metrics"] is None:
        return dict(schema_version=SCHEMA_VERSION, rules_version=r.RULES_VERSION, night_a=rep_a, night_b=rep_b,
                    change=None, withheld_text="Comparison withheld: at least one recording failed the quality check.")
    out = compare(int_a["change_estimate"], int_b["change_estimate"], r)
    for k, item in out.items():
        if not item["validated"]:
            item["text"] = NOT_VALIDATED_TEXT
            item["cohort_reference"]["source"] = r.COHORT_REFERENCE_SOURCE
    return dict(schema_version=SCHEMA_VERSION, rules_version=r.RULES_VERSION,
                night_a=rep_a, night_b=rep_b, change=out)
