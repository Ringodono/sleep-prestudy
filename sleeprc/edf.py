"""Reading EDF recordings into a channel-agnostic Recording."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

EPOCH = 30  # seconds


@dataclass
class Recording:
    """Signals of one night. ``signals`` maps channel label -> (samples, sampling rate)."""
    path: str
    start: datetime
    signals: dict

    def n_epochs(self, channel):
        x, fs = self.signals[channel]
        return int(len(x) / fs // EPOCH)

    def epoch_at(self, when):
        """Index of the epoch that contains clock time ``when`` (datetime.time or datetime)."""
        if not isinstance(when, datetime):
            when = datetime.combine(self.start.date(), when)
            if when < self.start - timedelta(hours=6):  # after midnight
                when += timedelta(days=1)
        return max(int((when - self.start).total_seconds() // EPOCH), 0)


def read_edf(path, want=None):
    """Return {label: (signal in physical units, sampling rate)}, all labels, start time.

    Minimal reader; tolerates the slightly non-standard headers of some hospital files.
    """
    buf = Path(path).read_bytes()
    text = lambda a, b: buf[a:b].decode("latin-1").strip()
    start = datetime.strptime(text(168, 176) + " " + text(176, 184), "%d.%m.%y %H.%M.%S")
    header, n_rec, dur, ns = int(text(184, 192)), int(text(236, 244)), float(text(244, 252)), int(text(252, 256))
    pos, fields = 256, []
    for width in (16, 80, 8, 8, 8, 8, 8, 80, 8, 32):
        fields.append([text(pos + i * width, pos + (i + 1) * width) for i in range(ns)])
        pos += ns * width
    labels, _, _, pmin, pmax, dmin, dmax, _, nsamp, _ = fields
    nsamp = [int(x) for x in nsamp]
    per_record = sum(nsamp)
    available = (len(buf) - header) // (2 * per_record)
    n_rec = available if n_rec <= 0 else min(n_rec, available)
    data = np.frombuffer(buf, "<i2", count=n_rec * per_record, offset=header).reshape(n_rec, per_record)
    out, pos = {}, 0
    for i, label in enumerate(labels):
        chunk = data[:, pos:pos + nsamp[i]]
        pos += nsamp[i]
        if want is not None and label not in want:
            continue
        lo, hi, dlo, dhi = float(pmin[i]), float(pmax[i]), float(dmin[i]), float(dmax[i])
        scale = (hi - lo) / (dhi - dlo)
        out[label] = ((chunk.ravel().astype(np.float32) - dlo) * scale + lo, nsamp[i] / dur)
    return out, labels, start


def load_recording(path, channels):
    """Read only ``channels`` from an EDF file; fails with the available labels if one is missing."""
    signals, labels, start = read_edf(path, want=set(channels))
    missing = [c for c in channels if c not in signals]
    if missing:
        raise ValueError(f"{path}: channel(s) {missing} not found; available: {labels}")
    return Recording(str(path), start, signals)
