"""C7 file-to-screen timing (criterion: <= 60 s per night, model loading included).
(1) CLI report for each of up to 10 Sleep-EDF telemetry nights (a fresh Python process each time, so start-up and model
loading are counted), (2) Streamlit page render of a report (5 runs). Writes results/c7_timing_<label>.txt.

Run from the repo root:  python scripts/c7_timing.py --label 8gb
Needs the nights from scripts/download_c7_sample.py and `pip install -e .[app]`."""
import argparse
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TELEMETRY = ROOT / "data/raw/sleep-edfx/sleep-telemetry"
LIMIT = 60.0

ap = argparse.ArgumentParser()
ap.add_argument("--label", default="local", help="name for the result file, e.g. 8gb")
ap.add_argument("--n", type=int, default=10, help="number of nights (C7 uses 10)")
args = ap.parse_args()


def ram_gb():
    try:
        import psutil
        return psutil.virtual_memory().total / 2**30
    except ImportError:
        return float("nan")


edfs = sorted(TELEMETRY.glob("ST7*J0-PSG.edf"))[: args.n]
if len(edfs) < args.n:
    sys.exit(f"found {len(edfs)} nights in {TELEMETRY}, need {args.n}: run python scripts/download_c7_sample.py")

lines = [f"C7 timing, label '{args.label}', {time.strftime('%Y-%m-%d %H:%M')}",
         f"machine: {platform.system()} {platform.release()}, {platform.machine()}, {os.cpu_count()} logical CPUs, "
         f"{ram_gb():.1f} GB RAM, Python {platform.python_version()}",
         f"processor: {platform.processor() or 'unknown'}", ""]
print("\n".join(lines), flush=True)

out = Path(tempfile.gettempdir()) / "c7_night.json"
env = {**os.environ, "OPENBLAS_NUM_THREADS": "1"}
cli = []
for i, edf in enumerate(edfs, 1):
    t = time.perf_counter()
    r = subprocess.run([sys.executable, "-m", "sleeprc", "report", str(edf), "-o", str(out)],
                       cwd=ROOT, capture_output=True, text=True, env=env)
    dt = time.perf_counter() - t
    if r.returncode != 0:
        sys.exit(f"{edf.name} failed:\n{r.stdout}\n{r.stderr}")
    cli.append(dt)
    line = f"night {i:2d} {edf.name}: {dt:5.1f} s  {'pass' if dt <= LIMIT else 'FAIL'}"
    lines.append(line)
    print(line, flush=True)

from streamlit.testing.v1 import AppTest  # noqa: E402
render = []
for _ in range(5):
    t = time.perf_counter()
    at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=60).run()
    render.append(time.perf_counter() - t)
    assert not at.exception, at.exception

worst = max(cli) + max(render)
lines += ["",
          f"CLI report (incl. Python start-up and model loading): median {statistics.median(cli):.1f} s, "
          f"max {max(cli):.1f} s",
          f"Streamlit page render: {[round(x, 2) for x in render]} s, median {statistics.median(render):.2f} s",
          f"file-to-screen: typical {statistics.median(cli) + statistics.median(render):.1f} s, worst {worst:.1f} s",
          f"nights within {LIMIT:.0f} s: {sum((c + max(render)) <= LIMIT for c in cli)}/{len(cli)}",
          f"C7: {'PASS' if worst <= LIMIT else 'FAIL'}"]
print("\n".join(lines[-6:]))
dest = ROOT / f"results/c7_timing_{args.label}.txt"
dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"saved {dest.relative_to(ROOT)}")
