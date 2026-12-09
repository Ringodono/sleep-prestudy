"""Download the needed files of four open PhysioNet sleep datasets, verified by SHA-256.

Sleep-EDF: the whole sleep-cassette study (153 nights) and the whole
  sleep-telemetry study (22 subjects, temazepam and placebo night).
Apnea-ECG: the 35 annotated records a01-a20, b01-b05, c01-c10.
sleep-accel: heart rate, motion and PSG labels.
UCDDB: PSG files, sleep stages and respiratory events (no Holter ECG).
"""
import hashlib
import os
import re
import sys
import ssl
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parent.parent / "data/raw"
BASE = "https://physionet-open.s3.amazonaws.com/"
TLS = ssl.create_default_context(cafile=certifi.where())
SETS = {
    "apnea-ecg/1.0.0": r"[abc]\d\d\.(dat|hea|apn|qrs)|additional-information\.txt",
    "ucddb/1.0.0": r"ucddb\d+(\.rec|_stage\.txt|_respevt\.txt)|SubjectDetails\.xls",
    "sleep-accel/1.0.0": r"(heart_rate|labels|motion)/\d+_\w+\.txt|LICENSE\.txt",
    "sleep-edfx/1.0.0": r"sleep-cassette/SC4\d\d\d\w\w-(PSG|Hypnogram)\.edf|SC-subjects\.xls"
                        r"|sleep-telemetry/ST7\d\d\d\w\w-(PSG|Hypnogram)\.edf|ST-subjects\.xls",
    # HMC (new-hospital test, docs/test_plan/hmc_plan.md); only after the plan was approved
    "hmc-sleep-staging/1.1": r"recordings/SN\d{3}(\.edf|_sleepscoring\.txt)|Subjects_info_aggregated\.txt|LICENSE\.txt",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "research-script/0.1"})
    with urllib.request.urlopen(req, timeout=300, context=TLS) as r:
        return r.read()


def fetch(job):
    url, path, digest = job
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        return None
    error = None
    for attempt in range(4):
        try:
            data = get(url)
            if hashlib.sha256(data).hexdigest() == digest:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                return None
            error = "checksum mismatch"
        except OSError as e:
            error = str(e)
        time.sleep(3 * (attempt + 1))
    return f"{path.name}: {error}"


def main():
    only = sys.argv[1:]  # optional dataset names, e.g. sleep-edfx
    for name, pattern in SETS.items():
        if only and name.split("/")[0] not in only:
            continue
        folder = ROOT / name.split("/")[0]
        jobs = []
        for line in get(BASE + name + "/SHA256SUMS.txt").decode().splitlines():
            digest, rel = line.split(maxsplit=1)
            # fullmatch on a fixed pattern also rules out path traversal
            if re.fullmatch(pattern, rel):
                jobs.append((BASE + name + "/" + urllib.parse.quote(rel), folder / rel, digest))
        print(f"{name}: {len(jobs)} files", flush=True)
        with ThreadPoolExecutor(max_workers=int(os.environ.get("THREADS", 6))) as pool:
            failed = [e for e in pool.map(fetch, jobs) if e]
        size = sum(p.stat().st_size for _, p, _ in jobs if p.exists())
        print(f"{name}: done, {size / 1e9:.2f} GB, {len(failed)} failed {failed[:5]}", flush=True)


if __name__ == "__main__":
    main()
