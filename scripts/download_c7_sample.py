"""Download only the 10 Sleep-EDF telemetry PSG nights used for the C7 timing check (about 270 MB, SHA-256 verified),
instead of the full data set. Run from the repo root: python scripts/download_c7_sample.py"""
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from download import BASE, ROOT, fetch, get  # noqa: E402

N = 10
NAME = "sleep-edfx/1.0.0"
jobs = []
for line in get(BASE + NAME + "/SHA256SUMS.txt").decode().splitlines():
    digest, rel = line.split(maxsplit=1)
    if re.fullmatch(r"sleep-telemetry/ST7\d\d\dJ0-PSG\.edf", rel):
        jobs.append((BASE + NAME + "/" + urllib.parse.quote(rel), ROOT / "sleep-edfx" / rel, digest))
jobs = sorted(jobs, key=lambda j: j[1].name)[:N]
for i, job in enumerate(jobs, 1):
    print(f"[{i}/{len(jobs)}] {job[1].name}", flush=True)
    error = fetch(job)
    if error:
        sys.exit(f"download failed: {error}")
print(f"done: {len(jobs)} files in {jobs[0][1].parent}")
