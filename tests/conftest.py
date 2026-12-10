"""pytest setup only; the test files themselves are unchanged.

test_quality.py loads a Sleep-EDF night when it is imported. Without the data that import fails and pytest stops
with a collection error, so here the module is reported as skipped instead (shown in the summary with the reason).
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NEEDS_DATA = {
    "test_quality.py": ROOT / "data/raw/sleep-edfx/sleep-telemetry/ST7082J0-PSG.edf",
}


class _MissingData(pytest.Module):
    def collect(self):
        missing = NEEDS_DATA[self.path.name]
        pytest.skip(f"needs {missing.relative_to(ROOT)} (get it with: python src/download.py sleep-edfx)")


def pytest_pycollect_makemodule(module_path, parent):
    needed = NEEDS_DATA.get(module_path.name)
    if needed is not None and not needed.exists():
        return _MissingData.from_parent(parent, path=module_path)
