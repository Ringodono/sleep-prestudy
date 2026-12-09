"""Quality gate on deliberately damaged copies of a real night (telemetry subject 8, placebo).
Runs with pytest or directly: python tests/test_quality.py"""
import sys
from datetime import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sleeprc.edf import Recording, load_recording  # noqa: E402
from sleeprc.report import Profile, night  # noqa: E402
from sleeprc.stager import LightGBMStager  # noqa: E402

EDF = ROOT / "data/raw/sleep-edfx/sleep-telemetry/ST7082J0-PSG.edf"
if not EDF.exists() and __name__ != "__main__":
    import pytest
    pytest.skip(f"needs {EDF.relative_to(ROOT)} (get it with: python src/download.py sleep-edfx)",
                allow_module_level=True)
STAGER = LightGBMStager()
BASE = load_recording(EDF, STAGER.channels)


def damaged(fn):
    sig = {c: (fn(c, x.copy(), fs), fs) for c, (x, fs) in BASE.signals.items()}
    return Recording(BASE.path, BASE.start, sig)


def run(rec):
    return night(rec, STAGER, lights_off=time(23, 20), profile=Profile("v1"))[0]


def test_clean_night_passes():
    rep = run(BASE)
    assert rep["quality"]["passed"] and rep["metrics"] is not None


def test_disconnected_eeg_rejected():
    def kill(c, x, fs):
        if c == "EEG Fpz-Cz":
            x[len(x) // 3:] = 0.0  # electrode off for the last two thirds
        return x
    rep = run(damaged(kill))
    assert not rep["quality"]["passed"] and rep["metrics"] is None and "flat" in rep["withheld_text"]


def test_volts_instead_of_microvolts_rejected():
    rep = run(damaged(lambda c, x, fs: x * 1e-6))
    assert not rep["quality"]["passed"] and "units" in rep["withheld_text"]


def test_short_recording_rejected():
    rep = run(damaged(lambda c, x, fs: x[: int(fs * 3600 * 2.5)]))  # 2.5 h from recording start
    assert not rep["quality"]["passed"] and "shorter" in rep["withheld_text"]


def test_nan_samples_rejected():
    def nan(c, x, fs):
        x[len(x) // 4: len(x) // 4 * 3] = np.nan
        return x
    rep = run(damaged(nan))
    assert not rep["quality"]["passed"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("pass", name)
