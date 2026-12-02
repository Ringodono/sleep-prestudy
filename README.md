# Sleep prestudy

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
