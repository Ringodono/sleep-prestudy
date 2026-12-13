"""Regression tests for two bugs found on 9 December 2026.

1. Model files with converted line endings (git core.autocrlf on Windows) fail to load in LightGBM, which stores
   tree sizes in bytes. .gitattributes keeps models/*.txt untouched; these tests load every model.
2. DOD alignment: DOD-O h5 signals start at the first epoch scored by all five scorers (index_min), while the scorer
   files cover the whole recording. Lights-off must not be applied twice (docs/test_plan/dodo_plan.md, Ek 1).
Run without pytest: python -c "import sys; sys.path.insert(0,'tests'); import test_regressions as t; [getattr(t,n)() for n in dir(t) if n.startswith('test_')]"
"""
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))


def test_all_models_load():
    import lightgbm as lgb
    files = sorted((ROOT / "models").glob("*.txt"))
    assert files, "no model files"
    for f in files:
        assert lgb.Booster(model_file=str(f)).num_trees() > 0, f.name


def test_gitattributes_protects_models():
    text = (ROOT / ".gitattributes").read_text()
    assert "models/*.txt -text" in text


def test_default_rules_are_v31_with_window_model():
    from sleeprc import report
    from sleeprc.stager import MODELS
    p = report.Profile(report.DEFAULT_RULES)
    assert p.rules.RULES_VERSION == "rules-v3.1-2026-12-13"
    assert (MODELS / p.rules.WINDOW_MODEL).exists()


def test_v31_changes_only_the_group_reference():
    """v3.1 must keep every tested v3 number; only the group reference (and its source text) may differ."""
    from sleeprc import rules_v3, rules_v31
    names = {k for k in dir(rules_v3) if k.isupper()}
    assert names == {k for k in dir(rules_v31) if k.isupper()}
    differ = {k for k in names if getattr(rules_v3, k) != getattr(rules_v31, k)}
    assert differ == {"RULES_VERSION", "COHORT_REFERENCE", "COHORT_REFERENCE_SOURCE"}
    assert rules_v31.COHORT_REFERENCE["TST"] == (22.0, 6.3, 37.6)


def _fake_record(tmp, lead, n_scored, trail, h5_starts_at_index_min):
    """Scorer files: `lead` unscored epochs, `n_scored` scored, `trail` unscored. Returns (path, hyps, truth)."""
    import h5py
    rng = np.random.default_rng(0)
    truth = rng.integers(0, 5, n_scored)
    full = np.r_[np.full(lead, -1), truth, np.full(trail, -1)]
    hyps = {f"scorer_{i}": full.copy() for i in range(1, 6)}
    sig = truth if h5_starts_at_index_min else full
    path = Path(tmp) / "rec.h5"
    with h5py.File(path, "w") as f:
        f["signals/eeg/C3_M2"] = np.zeros(len(sig) * 250 * 30, np.float32)
        f["hypnogram"] = sig
    return path, hyps


def test_dod_alignment_h5_starting_at_index_min():
    import dod_run as d
    with tempfile.TemporaryDirectory() as tmp:
        path, hyps = _fake_record(tmp, lead=37, n_scored=600, trail=12, h5_starts_at_index_min=True)
        assert d.lights_off_index(hyps) == 37
        assert d.signal_start_blind(path, hyps) == 37          # lights-off is signal epoch 0
        assert d.signal_start_scored(path, hyps) == 37         # reference read from epoch 37 of the scorer files


def test_site_calibration_from_table_and_apply():
    from sleeprc import rules_v3, site
    from sleeprc.metrics import NAMES
    rows = []
    for n in range(4):
        for m in NAMES:
            rows.append(dict(night=f"n{n}", metric=m, estimate=100 + n, expert=90 + n))  # tool +10 everywhere
    s = site.from_table(rows)
    assert s["k"] == 4 and all(abs(s["offset"][m] - 10) < 1e-9 for m in NAMES)
    out = site.apply({m: 50.0 for m in NAMES}, s, rules_v3)
    v, lo, hi, hw, lab = out["TST"]
    assert v == 40.0 and abs(hw - rules_v3.HALF_WIDTH["TST"] * (1 + 1 / 4) ** 0.5) < 1e-9
    with tempfile.TemporaryDirectory() as tmp:
        site.save(s, Path(tmp) / "s.json")
        assert site.load(Path(tmp) / "s.json") == s


def test_dod_alignment_h5_covering_whole_recording():
    import dod_run as d
    with tempfile.TemporaryDirectory() as tmp:
        path, hyps = _fake_record(tmp, lead=0, n_scored=600, trail=40, h5_starts_at_index_min=False)
        assert d.signal_start_blind(path, hyps) == 0
        assert d.signal_start_scored(path, hyps) == 0


def test_invalid_edf_gives_clear_message():
    """R10 (12 Dec 2026): a file that is not an EDF must raise a clear ValueError, not a parsing traceback."""
    import pytest
    from sleeprc.edf import read_edf
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "not_an_edf.edf"
        p.write_text("time,value\n0,1\n")
        with pytest.raises(ValueError, match="not a valid EDF file"):
            read_edf(p)
