# sleeprc: trust-layer library (Week 10)

EDF night in, trust-labelled JSON report out.

```
python -m sleeprc report NIGHT.edf --lights-off 23:20 -o night.json
python -m sleeprc compare A.edf B.edf --lights-off-a 23:20 --lights-off-b 23:53 -o pair.json
```

Run from the repository root with the project venv (`pip install -r requirements.txt`).
Default channels: `EEG Fpz-Cz` and `EOG horizontal` (change with `--eeg` / `--eog`).
Give the lights-off time: without it the window starts at the beginning of the recording
and the report carries a warning. Without `--lights-on`, the window ends 30 min after the
last sleep epoch (as in the pilot).

| Module | Role |
|---|---|
| `edf.py` | EDF reader, `Recording` |
| `stager.py` | **Stager interface** (`predict_proba(recording) -> (n_epochs, 5)`, stages W N1 N2 N3 REM) and the default `LightGBMStager` |
| `features.py` | epoch features of the default stager |
| `metrics.py` | TST, SE, SOL, WASO, REM %, N3 % (hard and soft) |
| `correction.py` | per-night correction (ridge, fitted on out-of-fold probabilities) |
| `rules.py` | **every frozen number** (rules-2026-12-02); nothing else in the code holds a threshold |
| `ranges.py`, `labels.py`, `compare.py` | 90% range, label rule (C4), change rule + C5 gate |
| `report.py` | JSON report (schema draft v0.1, to agree with the interface) |

Models in `models/` are rebuilt by `python scripts/train_default.py` (needs the cached pilot
data). `python scripts/check_against_pilot.py 8 13` checks that the library reproduces the
pilot's numbers on held-out telemetry nights (current result: identical, difference 0.000).
Example output: `examples/subject8_placebo_vs_temazepam.json` (about 3 s for two nights).

Open points: label texts are placeholders until the BME wording sheet; the JSON schema is a
draft for the interface; YASA as a second stager is the Week 10 stretch task.
