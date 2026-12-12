"""C7 file-to-screen timing (9 Dec criterion: <= 60 s per night): (1) CLI report for one EDF night, (2) Streamlit page
rendering a report. Run: python scripts/c7_timing.py   (needs the Sleep-EDF telemetry night and streamlit)
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv/Scripts/python.exe")
EDF = ROOT / "data/raw/sleep-edfx/sleep-telemetry/ST7082J0-PSG.edf"
OUT = Path(__import__("tempfile").gettempdir()) / "c7_night.json"

cli = []
for _ in range(3):
    t = time.perf_counter()
    subprocess.run([PY, "-m", "sleeprc", "--age", "66", "--sex", "M", "report", str(EDF), "--lights-off", "23:20",
                    "-o", str(OUT)], cwd=ROOT, check=True, capture_output=True,
                   env={**__import__("os").environ, "OPENBLAS_NUM_THREADS": "1"})
    cli.append(time.perf_counter() - t)

from streamlit.testing.v1 import AppTest  # noqa: E402
render = []
for _ in range(5):
    t = time.perf_counter()
    at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=60).run()
    render.append(time.perf_counter() - t)
    assert not at.exception, at.exception
print(f"CLI report, one night (incl. Python start-up): {[round(x, 1) for x in cli]} s, median {statistics.median(cli):.1f} s")
print(f"Streamlit page render (example two-night report): {[round(x, 2) for x in render]} s, median {statistics.median(render):.2f} s")
print(f"metrics shown: {len(at.metric)}, errors: {len(at.error)}")
