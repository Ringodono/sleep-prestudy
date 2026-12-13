# Sleep Report Card – pilot analysis

> Ekip belgeleri, teslim edilen ödevler ve haftalık iş planı: [docs/README.md](docs/README.md)

## Current state (read this first, 9 December 2026)
- **Product:** `python -m sleeprc report NIGHT.edf --lights-off 23:20` (default rules **v3.1**, `rules-v3.1-2026-12-13` = v3 `rules-v3-2026-12-09` with the group reference re-derived):
  whole-night window finder, v2 stager (night-normalised LightGBM + YASA), no correction, 90% ranges from
  three development datasets. Details: [docs/rules/v3_default.md](docs/rules/v3_default.md).
- **Results report:** [docs/reports/sonuclar_2026-12-09.pdf](docs/reports/sonuclar_2026-12-09.pdf) (supersedes the 8 Dec report).
- **Leakage audit and protocol:** [docs/rules/protokol_v3.md](docs/rules/protokol_v3.md). The pilot's Sleep-EDF numbers
  used a window ending at the expert's last sleep epoch; every number below the "Superseded" line and in
  `results/reliability.txt`, `labels.txt`, `telemetry.txt`, `change_counts.txt` comes from that window.
- **Confirmatory test (DOD-O, 55 apnoea patients, 5 scorers):** [docs/reports/dodo_sonuc.md](docs/reports/dodo_sonuc.md).
  v3 failed C1/C3/C4 for TST and SE (bias +17.5 min); epoch agreement 0.839 vs 0.806 for a single scorer.
  Run 1 was invalid (alignment bug in the evaluation code, [docs/test_plan/dodo_plan.md](docs/test_plan/dodo_plan.md) Ek 1).
- **Second confirmatory test (HMC, new hospital and device, 151 patients):** [docs/reports/hmc_sonuc.md](docs/reports/hmc_sonuc.md).
  TST passes C3 and C4 but fails C1 (bias −18.9 min); with 15 locally scored nights (`--site`), TST passes C1/C3/C4
  in most splits. The sign of the offset depends on the group (DOD-O +17.5, HMC −18.9 min).
- **Site calibration in the product:** `python -m sleeprc calibrate local.csv -o site.json`, then `--site site.json` ([sleeprc/README.md](sleeprc/README.md)).
- **v3 pipeline scripts** (Windows: set `OPENBLAS_NUM_THREADS=1`): `src/v3_baseline.py`, `src/v3_window.py`,
  `src/v3_stager.py`, `scripts/freeze_v3.py`, `src/dod_run.py --set dodo`, `src/export_per_night_v3.py`.
- **Handover / how to continue on another machine:** [docs/DEVAM.md](docs/DEVAM.md).

## Earlier canonical analysis (2 December 2026; Sleep-EDF numbers use the leaky window)
This is the analysis behind the team's revised proposal and Assignment 2. Everything
below the line "Superseded" is kept only for history; its numbers come from earlier,
smaller runs (notably the first 39-night run) and must not be cited.

Data (PhysioNet, open licences, SHA-256 checked by `src/download.py`):
- Sleep-EDF Expanded 1.0.0: all 153 sleep-cassette nights (78 healthy adults) and the
  44 sleep-telemetry nights (22 people, temazepam vs placebo)
- sleep-accel 1.0.0 (31 people, Apple Watch)
- UCDDB 1.0.0 (25 nights, second hospital) – reserved for the confirmatory test; not
  used for any threshold

Commands (Python 3.12, `pip install -r requirements.txt`):
```
python -I src/download.py sleep-edfx          # plus: apnea-ecg, ucddb, sleep-accel
python -I src/reliability.py                  # -> results/reliability.txt (ranges, corrections)
python -I src/telemetry.py                    # -> results/telemetry.txt (drug comparison)
python -I src/labels.py                       # -> results/labels.txt (coverage, labels, change rule)
python -I src/change_counts.py                # -> results/change_counts.txt (caught/missed/false, group CIs)
```
Canonical result files: `results/reliability.txt`, `results/telemetry.txt`,
`results/labels.txt`, `results/change_counts.txt`. `results/subset39/` holds the
superseded 39-night run.

Status: exploratory. Thresholds in the proposal were set after seeing these results
and are frozen as of 2 December 2026; the confirmatory tests (nested
leave-one-person-out on Sleep-EDF, one run on UCDDB) have not been run yet.

---
## Superseded (kept for history)

First experiments on four open PhysioNet sleep datasets, no hardware needed.
Every number is from subject-wise cross-validation (a person is never in both
training and test) unless stated.

## Run

```sh
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/download.py      # about 6 GB, SHA-256 verified
.venv/bin/python src/apnea.py
.venv/bin/python src/sleepedf.py
.venv/bin/python src/accel.py
.venv/bin/python src/transfer.py      # needs sleepedf.py to have run
```

Outputs are in `results/`.

## Data

| Dataset | Used | Licence |
|---|---|---|
| [Sleep-EDF Expanded](https://physionet.org/content/sleep-edfx/) | first 20 subjects (39 nights) of the cassette study | ODC-By |
| [Apnea-ECG](https://physionet.org/content/apnea-ecg/) | 35 annotated records | ODC-By |
| [Wrist motion, heart rate and PSG](https://physionet.org/content/sleep-accel/) | 31 people | ODC-By |
| [St. Vincent's / UCD apnea database](https://physionet.org/content/ucddb/) | 25 nights, PSG only | ODC-By |

## Findings

**Sleep-EDF, five-stage scoring from EEG/EOG (LightGBM)**

| Channels | Accuracy | Kappa |
|---|---|---|
| Fpz-Cz | 0.826 | 0.761 |
| Fpz-Cz + EOG | 0.849 | 0.791 |
| Fpz-Cz + Pz-Oz + EOG | 0.860 | 0.806 |
| + EMG | 0.860 | 0.807 |

One EEG channel gives most of the accuracy. The EMG here is a 1 Hz envelope,
which limits what it can add.

**Deferring unsure epochs to an expert (Fpz + EOG)**: reviewing the 20% least
confident epochs raises accuracy from 0.849 to 0.944 (random 20%: 0.879) and
catches 63% of the errors. The expert is assumed to equal the reference label.
The idea is already published (see Literature).

**Apnea-ECG, minute-by-minute**: record-wise folds give accuracy 0.845 and
sensitivity 0.730; subject-wise folds give 0.766 and 0.518. Recordings of the
same person (matched on age, sex, height, weight: 35 records, 25 people) must
stay together.

**Wrist data, wake/NREM/REM**: accuracy 0.768 against 0.690 for always saying
NREM; sleep is found in 97% of epochs but wake in only 47%. Total sleep time
error is 17 min on average. An interval of +/-33 min covered 90% of nights
(+/-23 min covered 81%, target 80%), by leave-one-person-out.

**Transfer to another dataset**: a Sleep-EDF model reaches 0.814 accuracy on
unseen Sleep-EDF subjects but 0.544 on UCDDB (majority class 0.343). Across the 25
UCDDB nights, mean model confidence correlates with night accuracy
(Spearman +0.40, p = 0.047), a feature-shift score does not (+0.04).

## Literature (one search each, titles and abstracts only)

- Deferral to a human scorer: [Kang et al. 2021](https://doaj.org/article/f525a8c418a8454896bb376251306434), [aSAGA](https://arxiv.org/pdf/2310.02032), [Bechny et al.](https://arxiv.org/pdf/2312.14996).
- Channel choice: EEG matters most, EOG adds 1-2 points, EMG least ([comparison on four datasets](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11674470/)).
- Apnea-ECG: a [subject-independent evaluation](https://pubmed.ncbi.nlm.nih.gov/35062470/) shows that subject-dependent splits inflate accuracy.
- No study found that combines wrist-wearable sleep staging with intervals for total sleep time.

## Limitations

- Small samples: 20 subjects (Sleep-EDF), 31 (wrist), 25 nights (UCDDB).
- Sleep-EDF subjects are healthy or mildly affected; UCDDB subjects were referred for suspected apnea.
- The reference labels are one scorer's view; scorers agree only to kappa 0.63-0.76, so some "errors" are label noise.
- The night-level correlation on UCDDB has p = 0.047 from 25 nights, one of several tests.
- Interval coverage is estimated on the same 31 people.
- Literature checks were a single search per idea.

## Sleep-quality metrics (idea 3a, `src/quality.py` -> `results/quality.txt`)
Nightly TST, sleep efficiency, sleep onset latency, WASO, REM % and N3 % from
the predicted hypnogram, compared with the scored one (Bland-Altman).
Sleep-EDF window: lights-off (subject sheet) to 30 min after the last sleep.

| metric | EEG+EOG error SD | night-to-night SD (same person) | watch error SD |
|---|---|---|---|
| TST (min) | 31.7 | 69.0 | 20.7 |
| sleep efficiency (%) | 5.8 | 7.8 | 4.8 |
| sleep onset latency (min) | 23.8 | 28.9 | 11.1 |
| WASO (min) | 28.4 | 19.0 | 19.0 (mean 20.5) |
| REM (% TST) | 6.0 | 4.5 | 13.4 |
| N3 (% TST) | 3.2 | 4.9 | - |

- EEG measures TST, efficiency and N3 more precisely than they vary from night
  to night in the same person; WASO and REM % it does not.
- The watch gets TST and efficiency right in these healthy sleepers (wake is
  only 9% of epochs), but not WASO or REM %.
- Tuning the watch's wake threshold for balanced epoch accuracy catches 76% of
  wake instead of 47% but makes every nightly metric worse (TST bias -51 min):
  the threshold has to be chosen for the metric, not for epoch accuracy.
- Smoothing over 3 epochs changes almost nothing.

## Project layers (2026-12-02)
Data added: the whole Sleep-EDF telemetry study (22 people, temazepam and
placebo night). Per-night features and out-of-fold probabilities are cached in
`data/nights_*.pkl` by `src/nights.py`.

### Layer 1, metric-aware estimation (`src/reliability.py` -> `results/reliability.txt`)
SD of error (bias), leave-one-person-out:

| metric | EEG argmax | EEG recalibrated | watch argmax | watch recalibrated |
|---|---|---|---|---|
| TST (min) | 31.7 (+1.7) | 35.2 (+0.5) | 20.7 (+10.5) | 19.9 (+0.2) |
| WASO (min) | 28.4 (+13.2) | 22.3 (-0.3) | 19.0 (-5.2) | 17.8 (+0.6) |
| REM (% TST) | 6.0 (+1.0) | 5.8 (-0.2) | 13.4 (-4.3) | 9.1 (-0.2) |

Recalibration from night-level summaries removes the biases and helps exactly
the weak metrics (EEG WASO, watch REM); for metrics that were already good it
adds a little noise (39 and 31 nights). Tuning a wake threshold per metric did
not help.

### Layer 2, per-night intervals
Constant intervals (other people's error quantiles) hit their coverage. Scaling
them by the night's uncertainty (mean entropy) works for EEG: the 20% nights
with the widest intervals have far larger errors (TST 48.9 vs 14.7 min, WASO
30.7 vs 10.3 min). For the watch the entropy does not track the error
(negative correlation), so only constant intervals are usable there.

### Layer 3, does EEG see a sleeping pill? (`src/telemetry.py` -> `results/telemetry.txt`)
Temazepam minus placebo, 22 people:

| metric | expert | model trained on healthy people (r with expert, per person) |
|---|---|---|
| TST (min) | +14.6 (p=0.09) | +17.2 (p=0.03), r=0.92 |
| sleep efficiency (%) | +2.9 (p=0.05) | +3.8 (p=0.01), r=0.96 |
| WASO (min) | -12.7 (p=0.05) | -21.7 (p=0.003), r=0.89 |
| REM (% TST) | -0.1 (p=0.95) | -1.2 (p=0.04), r=0.36 |

- The per-person drug effects on TST, efficiency and WASO agree closely with
  the expert's (r 0.89-0.96), even with a model trained on other people.
- But the model overstates the WASO effect and finds a REM effect the experts
  do not: a device can manufacture a "drug effect".
- Epoch accuracy drops from 0.84 to 0.735 on this population (0.820 if trained
  on it), and single-night REM is biased by -14 points; the paired difference
  cancels most of that bias.

### EEG only vs EEG + EOG (check after team feedback, 2026-12-02)
The cassette results above use Fpz-Cz EEG plus horizontal EOG. Re-running layers
1-2 with the EEG channel alone (first half of the cached features):
epoch accuracy 0.820 vs 0.840; nightly metric errors similar (TST SD 32.5 vs
31.7 min, SE 6.5 vs 5.8 %, WASO 30.8 vs 28.4 min, N3 3.4 vs 3.2 %; SOL better
with EEG alone, 9.0 vs 23.8 min). But the unreliable-night flag stops working
for TST and SE with EEG alone (flagged vs rest TST error 17 vs 20 min, against
49 vs 15 min with EOG); it still works for WASO (30 vs 12 min). The product's
input is therefore one EEG plus one EOG channel.

### Full cassette set (153 nights, 78 people) — supersedes the 39-night numbers above
`src/download.py` now fetches all cassette nights; `results/subset39/` keeps the
first run. Re-running `reliability.py`, `telemetry.py` and `labels.py`:
- Epoch accuracy 0.80. Error SD vs within-person SD: TST 34.3 vs 53.4 min, SE
  5.7 vs 9.9, SOL 16.6 vs 22.4 min, WASO 38.2 vs 93.9 min, REM 7.2 vs 6.0, N3 4.4 vs 4.8.
- Correction removes biases but no longer reduces error spread (WASO 38.2 → 39.0).
- 90% ranges cover 90% of nights for every metric.
- Label rule (half-width <= within-person SD): works for TST (94% vs 87% within
  tolerance), SE (95% vs 84%) and REM (94% vs 81%); N3 never reliable; WASO
  uninformative (tolerance 94 min). The night-level flag is NOT confirmed
  (TST 22.4 vs 22.1 min) — the 39-night 3x result was chance.
- Drug test: r 0.88/0.88/0.83 (TST/SE/WASO); change bias TST +8.2 min, SE +1.9,
  WASO −13.8; change rule (healthy two-night threshold, TST 70 min): 6 changes
  reported, 0 wrong sign, 2 unconfirmed; REM group effect no longer significant.
