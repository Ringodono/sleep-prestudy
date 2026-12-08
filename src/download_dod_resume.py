"""Resumable DOD-H download: fetch each record's compressed bytes from inside the Zenodo zip with
HTTP range requests (continuing from the last byte after a dropped connection), then inflate locally.
Run: THREADS=8 .venv/bin/python -u src/download_dod_resume.py"""
import os
import struct
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from remotezip import RemoteZip

URL = "https://zenodo.org/records/15900394/files/dodh.zip?download=1"
OUT = Path(__file__).resolve().parent.parent / "data/raw/dod/dodh"
S = requests.Session()
S.headers["User-Agent"] = "dataset-downloader"


def data_start(info):
    h = S.get(URL, headers={"Range": f"bytes={info.header_offset}-{info.header_offset + 29}"}, timeout=60).content
    n, m = struct.unpack("<HH", h[26:30])
    return info.header_offset + 30 + n + m


def fetch(info):
    target = OUT / Path(info.filename).name
    if target.exists():
        return target.name, "cached"
    comp = target.with_suffix(".deflate")
    for attempt in range(60):
        try:
            start = data_start(info)
            have = comp.stat().st_size if comp.exists() else 0
            if have < info.compress_size:
                end = start + info.compress_size - 1
                with S.get(URL, headers={"Range": f"bytes={start + have}-{end}"}, stream=True, timeout=60) as r:
                    r.raise_for_status()
                    with open(comp, "ab") as f:
                        for chunk in r.iter_content(1 << 20):
                            f.write(chunk)
            if comp.stat().st_size >= info.compress_size:
                break
        except Exception:
            time.sleep(min(5 * (attempt + 1), 30))
    else:
        return target.name, "failed"
    d, tmp = zlib.decompressobj(-15), target.with_suffix(".inflating")
    with open(comp, "rb") as src, open(tmp, "wb") as dst:
        while chunk := src.read(1 << 22):
            dst.write(d.decompress(chunk))
        dst.write(d.flush())
    if tmp.stat().st_size != info.file_size:
        tmp.unlink(); comp.unlink()
        return target.name, "size mismatch, retry later"
    tmp.rename(target); comp.unlink()
    return target.name, "ok"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with RemoteZip(URL) as z:
        infos = [i for i in z.infolist() if i.filename.endswith(".h5") and not Path(i.filename).name.startswith("._")]
    todo = [i for i in infos if not (OUT / Path(i.filename).name).exists()]
    print(f"{len(infos)} records, {len(todo)} to fetch", flush=True)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", 8))) as pool:
        for k, (name, status) in enumerate(pool.map(fetch, todo), 1):
            print(f"{k}/{len(todo)} {name} {status}", flush=True)


if __name__ == "__main__":
    main()
