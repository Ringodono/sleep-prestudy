"""Sleep Report Card: trust layer for automatically scored sleep metrics.

Pipeline: EDF recording -> stager (per-epoch stage probabilities) -> nightly
metrics -> per-night correction -> population-calibrated 90% range -> label,
and for two nights a change check. All thresholds live in ``rules.py`` and are
the ones frozen on 2 December 2026 (proposal Section 3, tag rules-2026-12-02).
"""
__version__ = "0.1.0"
