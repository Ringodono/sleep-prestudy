"""The interface can read every example report (app/reading.py). No Streamlit or data needed."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from reading import METRICS, parse, read_text  # noqa: E402

EXAMPLES = sorted((ROOT / "examples").glob("*.json"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_parse(path):
    rep = parse(path.read_bytes())
    assert rep.nights
    for night in rep.nights:
        if night.quality_passed:
            assert [m.key for m in night.metrics] == METRICS
            assert all(m.low <= m.value <= m.high for m in night.metrics)


def test_single_night_and_failed_quality():
    two = json.loads(read_text(EXAMPLES[0].read_bytes())[0])
    night = two["night_a"]
    single = parse(json.dumps(night).encode())
    assert len(single.nights) == 1 and len(single.nights[0].metrics) == 6
    night = dict(night, metrics=None, hypnogram=None, withheld_text="quality failed",
                 quality=dict(night["quality"], passed=False))
    failed = parse(json.dumps(night).encode()).nights[0]
    assert not failed.quality_passed and failed.metrics == [] and failed.withheld_text == "quality failed"


def test_unknown_schema_is_flagged():
    two = json.loads(read_text(EXAMPLES[0].read_bytes())[0])
    two["schema_version"] = "9.9"
    assert any("9.9" in n for n in parse(json.dumps(two).encode()).notes)
