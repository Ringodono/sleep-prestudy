# sleeprc: trust-layer library (Week 10)

EDF night in, trust-labelled JSON report out.

```
python -m sleeprc report NIGHT.edf --lights-off 23:20 -o night.json
python -m sleeprc compare A.edf B.edf --lights-off-a 23:20 --lights-off-b 23:53 -o pair.json
```

Default rules: **v3.1** (`rules-v3.1-2026-12-13`): v3 (`rules-v3-2026-12-09`, `docs/rules/v3_default.md`: whole-night
window finder, v2 stager, no correction) with the group reference re-derived for v3; every tested number is v3's.
Use `--rules v3` to reproduce the frozen DOD-O and HMC runs, `--rules v2.1 | v2 | v1` for earlier rule sets.

### Site calibration (new laboratory or patient group)
```
python -m sleeprc calibrate local.csv -o site.json                 # CSV: night, metric, estimate, expert
python -m sleeprc --site site.json report NIGHT.edf --lights-off 23:20
```
`estimate` is this tool's uncalibrated value (from an earlier report), `expert` the local scorers' value for
the same night, one row per night and metric (TST, SE, SOL, WASO, REM, N3). Frozen procedure
(`docs/rules/site_calibration.md`): values shifted by the mean local offset, ranges widened by sqrt(1 + 1/k).
The report records the offsets and warns below 15 nights: in a noisy group (DOD-O) the offset from 5 nights is
off by about 11 min of TST, from 20 nights by about 5 min (`results/v3_calibration_k.txt`, exploratory).
Two-night comparisons are unaffected (a constant offset cancels).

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

## Week 10 stager decision (frozen rule)

`results/stager_trial.txt` (`src/yasa_probs.py`, `src/stager_trial.py`): same trust layer,
leave-one-person-out on 153 nights, drug test on 22 pairs.

| | Team model | YASA 0.8.1 (zero-shot) | Average of both (exploratory) |
|---|---|---|---|
| Epoch accuracy, Sleep-EDF healthy | 0.804 | 0.775 | 0.811 |
| Epoch accuracy, drug study (other population) | 0.715 | **0.809** | 0.815 |
| TST error SD / half-width / label | 32.7 / 47.9 / reliable | 35.0 / 57.4 / caution | 31.7 / 47.8 / reliable |
| SE error SD / half-width / label | 5.7 / 8.7 / reliable | 6.0 / 9.3 / reliable | 5.3 / 7.9 / reliable |
| C3 coverage, all metrics | pass | pass | pass |
| C5 individual change | not validated | not validated | not validated |

Decision under the frozen rule: **the team model stays the default stager** (YASA meets C3
but its TST and SE errors are larger, and TST would drop to "caution"). The nested run also
reproduces the frozen half-widths (47.9, 8.7, 16.7, 53.0, 8.1, 7.6). YASA is available as
`--stager yasa` (uncalibrated; the report says so). Its better accuracy on the drug-study
population and the stronger average of both are exploratory findings, not frozen options.

Open points: label texts are placeholders until the BME wording sheet; the JSON schema is a
draft for the interface.

## v2.1: default since 8 December 2026 (later the same day)

v2 stager WITHOUT the per-night correction, plus a hard-night indicator (`docs/rules/v21_default.md`).
The Sleep-EDF-fitted correction caused the +14 to +20 min external offset; without it, TST bias is
+0.8 (UCDDB) and +1.0 min (DOD-H). `--correction` (= `--rules v2`) restores it.

## v2 (default earlier on 8 December 2026)

v2 became the default after both external tests (UCDDB, DOD-H), where it beat v1 on every
criterion (`docs/reports/sonuclar_2026-12-08.pdf`). Use `--rules v1` for the 2 December rules.
Worked example with v2: `docs/worked_example.md`.

### Originally a pre-registered second candidate

`python -m sleeprc --age 66 --sex M report NIGHT.edf --lights-off 23:20`

Average of the night-normalised team model and YASA, frozen as `rules-v2-2026-12-08`
(`rules_v2.py`, generated by `scripts/freeze_v2.py`). v1 stays the primary analysis; v2's
clean test is the single UCDDB run (see `docs/rules/v2_freeze.md`). `scripts/check_v2_against_trial.py`
confirms the library reproduces the trial (difference 0.000). About 5 s per night.
Supplementary individual-change analysis on healthy pairs: `results/c5_healthy_pairs.txt`.

## Input quality gate

`quality.py` withholds the report (metrics and hypnogram set to null, `withheld_text` gives the
reason) when the analysis window is shorter than 3 h, a channel is sampled below 60 Hz, a
channel's typical amplitude is outside 2–300 µV (wrong units or channel), or more than 20% of
epochs are flat (< 0.5 µV SD), artefactual (SD > 10 × the channel's median) or non-finite.
On all 197 Sleep-EDF nights none is rejected (worst night 11.7% bad epochs;
`results/quality_calibration.txt`). `tests/test_quality.py` checks damaged copies of a real night
(electrode off, volts instead of µV, 2.5 h recording, NaN samples).
