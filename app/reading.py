"""Reading sleeprc JSON reports for the interface.

Every field the interface uses is read here, so a schema change is fixed in this file only.
Written for report schema 0.1 (sleeprc/report.py). No Streamlit import: tests can use it directly.
"""
import json
from dataclasses import dataclass, field

SUPPORTED_SCHEMA = "0.1"
METRICS = ["TST", "SE", "SOL", "WASO", "REM", "N3"]
# AASM terms from the BME definition sheet (C8 "consistent terminology")
METRIC_NAMES = dict(TST="Total Sleep Time", SE="Sleep Efficiency", SOL="Sleep Onset Latency",
                    WASO="Wake After Sleep Onset", REM="REM %", N3="N3 %")
STAGES = ["W", "N1", "N2", "N3", "REM"]


@dataclass
class Metric:
    key: str
    name: str
    value: float
    unit: str
    low: float
    high: float
    label: str        # reliable | caution | not_eligible
    label_text: str


@dataclass
class Night:
    file: str
    recording_start: str
    stager: str
    rules_version: str
    window_minutes: float
    warnings: list
    quality_passed: bool
    withheld_text: str | None
    hard_night: bool
    difficulty_text: str | None
    hypnogram: list | None
    metrics: list = field(default_factory=list)   # empty when the quality check failed


@dataclass
class Change:
    key: str
    name: str
    validated: bool
    change: float | None = None       # validated metrics only
    threshold: float | None = None
    reported: bool | None = None
    text: str | None = None           # not validated: the fixed explanation text
    cohort_mean: float | None = None
    cohort_ci95: list | None = None
    cohort_source: str | None = None


@dataclass
class Report:
    schema_version: str
    rules_version: str
    nights: list                      # one Night, or two (A, B) for a comparison
    changes: list | None = None       # comparison only; None when withheld
    withheld_text: str | None = None  # comparison withheld (a night failed the quality check)
    notes: list = field(default_factory=list)  # problems found while reading, shown to the user
    encoding_note: str | None = None           # file was not UTF-8 (minor, shown small)


def read_text(raw: bytes):
    """Decode a report file. The CLI writes with the system encoding, so files made on Windows may not be UTF-8."""
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return raw.decode("cp1254"), "File was written with the Windows (cp1254) encoding, not UTF-8."


def _night(d):
    diff = d.get("night_difficulty") or {}
    metrics = []
    for k in METRICS:
        m = (d.get("metrics") or {}).get(k)
        if m is None:
            continue
        low, high = m["range90"]
        metrics.append(Metric(k, METRIC_NAMES[k], m["value"], m["unit"], low, high, m["label"], m["label_text"]))
    return Night(
        file=d["input"]["file"], recording_start=d["input"]["recording_start"], stager=d["stager"],
        rules_version=d["rules_version"], window_minutes=d["window"]["minutes"], warnings=d.get("warnings", []),
        quality_passed=d["quality"]["passed"], withheld_text=d.get("withheld_text"),
        hard_night=bool(diff.get("hard_night")), difficulty_text=diff.get("text"),
        hypnogram=d.get("hypnogram"), metrics=metrics)


def _change(k, c):
    ref = c.get("cohort_reference") or {}
    return Change(k, METRIC_NAMES[k], c["validated"], change=c.get("change"), threshold=c.get("threshold"),
                  reported=c.get("reported"), text=c.get("text"), cohort_mean=ref.get("mean"),
                  cohort_ci95=ref.get("ci95"), cohort_source=ref.get("source"))


def parse(raw: bytes) -> Report:
    text, encoding_note = read_text(raw)
    d = json.loads(text)
    notes = []
    if d.get("schema_version") != SUPPORTED_SCHEMA:
        notes.append(f"Report schema {d.get('schema_version')!r}; this page was written for {SUPPORTED_SCHEMA!r}, "
                     "so some fields may be missing or shown wrongly.")
    if "night_a" in d:  # two-night comparison
        changes = None if d.get("change") is None else [_change(k, d["change"][k]) for k in METRICS if k in d["change"]]
        return Report(d["schema_version"], d["rules_version"], [_night(d["night_a"]), _night(d["night_b"])],
                      changes, d.get("withheld_text"), notes, encoding_note)
    return Report(d["schema_version"], d["rules_version"], [_night(d)], notes=notes, encoding_note=encoding_note)
