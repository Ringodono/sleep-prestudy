"""Download DOD-H (Dreem Open Datasets, healthy, 25 records, MIT licence) from Zenodo record 15900394,
one .h5 at a time from inside the remote zip (no 22 GB zip on disk), plus the five scorers'
hypnograms from github.com/Dreem-Organization/dreem-learning-evaluation (MIT).
Run: THREADS=4 .venv/bin/python src/download_dod.py"""
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from remotezip import RemoteZip

URL = "https://zenodo.org/records/15900394/files/dodh.zip?download=1"
OUT = Path(__file__).resolve().parent.parent / "data/raw/dod"


def fetch(name, tries=6):
    import time
    for attempt in range(1, tries + 1):
        try:
            return _fetch(name)
        except Exception as e:  # dropped connections: retry the whole file
            (OUT / "dodh" / Path(name).name).with_suffix(".part").unlink(missing_ok=True)
            if attempt == tries:
                return name, f"failed: {e.__class__.__name__}"
            time.sleep(10 * attempt)


def _fetch(name):
    target = OUT / "dodh" / Path(name).name
    if target.exists():
        return name, "cached"
    with RemoteZip(URL) as z:
        tmp = target.with_suffix(".part")
        with z.open(name) as src, open(tmp, "wb") as dst:
            while chunk := src.read(1 << 22):
                dst.write(chunk)
        tmp.rename(target)
    return name, "ok"


def main():
    (OUT / "dodh").mkdir(parents=True, exist_ok=True)
    if not (OUT / "dreem-learning-evaluation").exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1",
                        "https://github.com/Dreem-Organization/dreem-learning-evaluation", str(OUT / "dreem-learning-evaluation")], check=True)
    with RemoteZip(URL) as z:
        names = [i.filename for i in z.infolist() if i.filename.endswith(".h5") and not Path(i.filename).name.startswith("._")]
    print(len(names), "records", flush=True)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", 4))) as pool:
        for i, (n, s) in enumerate(pool.map(fetch, names), 1):
            print(f"{i}/{len(names)} {Path(n).name} {s}", flush=True)


if __name__ == "__main__":
    main()
