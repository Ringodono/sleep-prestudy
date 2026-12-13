"""References (IEEE) and appendix content for the final report."""

REFS = {
    "aasm": "American Academy of Sleep Medicine, _The AASM Manual for the Scoring of Sleep and Associated Events_, "
            "Version 3. Darien, IL, USA: AASM, 2023.",
    "ohayon": "M. Ohayon _et al._, \"National Sleep Foundation's sleep quality recommendations: First report,\" "
              "_Sleep Health_, vol. 3, no. 1, pp. 6–19, 2017, doi: 10.1016/j.sleh.2016.11.006.",
    "vallat": "R. Vallat and M. P. Walker, \"An open-source, high-performance tool for automated sleep staging,\" "
              "_eLife_, vol. 10, art. e70092, 2021, doi: 10.7554/eLife.70092.",
    "rosenberg": "R. S. Rosenberg and S. Van Hout, \"The American Academy of Sleep Medicine inter-scorer reliability "
                 "program: Sleep stage scoring,\" _J. Clin. Sleep Med._, vol. 9, no. 1, pp. 81–87, 2013, "
                 "doi: 10.5664/jcsm.2350.",
    "chinoy": "E. D. Chinoy _et al._, \"Performance of seven consumer sleep-tracking devices compared with "
              "polysomnography,\" _Sleep_, vol. 44, no. 5, art. zsaa291, 2021, doi: 10.1093/sleep/zsaa291.",
    "menghini": "L. Menghini _et al._, \"A standardized framework for testing the performance of sleep-tracking "
                "technology: Step-by-step guidelines and open-source code,\" _Sleep_, vol. 44, no. 2, art. zsaa170, "
                "2021, doi: 10.1093/sleep/zsaa170.",
    "bland86": "J. M. Bland and D. G. Altman, \"Statistical methods for assessing agreement between two methods of "
               "clinical measurement,\" _Lancet_, vol. 327, no. 8476, pp. 307–310, 1986, doi: 10.1016/S0140-6736(86)90837-8.",
    "bland99": "J. M. Bland and D. G. Altman, \"Measuring agreement in method comparison studies,\" _Stat. Methods "
               "Med. Res._, vol. 8, no. 2, pp. 135–160, 1999, doi: 10.1177/096228029900800204.",
    "baron": "K. G. Baron, S. Abbott, N. Jao, N. Manalo, and R. Mullen, \"Orthosomnia: Are some patients taking the "
             "quantified self too far?\" _J. Clin. Sleep Med._, vol. 13, no. 2, pp. 351–354, 2017, "
             "doi: 10.5664/jcsm.6472.",
    "khandani": "S. Khandani, \"Engineering design process: Education transfer plan,\" Industry Initiatives for "
                "Science and Math Education (IISME) and Solectron Corp., Milpitas, CA, USA, 2005.",
    "fda": "U.S. Food and Drug Administration, \"General Wellness: Policy for Low Risk Devices,\" Guidance for "
           "Industry and FDA Staff, 6 Jan. 2026.",
    "mdr": "European Union, \"Regulation (EU) 2017/745 of the European Parliament and of the Council of 5 April 2017 "
           "on medical devices,\" _Off. J. Eur. Union_, vol. L 117, 2017.",
    "titck": "Türkiye İlaç ve Tıbbi Cihaz Kurumu, \"Tıbbi Cihaz Yönetmeliği,\" _Resmî Gazete_, no. 31499 (Mükerrer), 2 Jun. 2021.",
    "wcag": "World Wide Web Consortium, \"Web Content Accessibility Guidelines (WCAG) 2.1,\" W3C Recommendation, "
            "Jun. 2018.",
    "iec62366": "International Electrotechnical Commission, _Medical devices – Part 1: Application of usability "
                "engineering to medical devices_, IEC 62366-1:2015+AMD1:2020, 2020.",
    "kvkk": "Republic of Türkiye, \"Law No. 6698 on the Protection of Personal Data,\" _Resmî Gazete_, no. 29677, "
            "7 Apr. 2016.",
    "vovk": "V. Vovk, A. Gammerman, and G. Shafer, _Algorithmic Learning in a Random World_. New York, NY, USA: "
            "Springer, 2005.",
    "varma": "S. Varma and R. Simon, \"Bias in error estimation when using cross-validation for model selection,\" "
             "_BMC Bioinformatics_, vol. 7, art. 91, 2006, doi: 10.1186/1471-2105-7-91.",
    "walch": "O. Walch, Y. Huang, D. Forger, and C. Goldstein, \"Sleep stage prediction with raw acceleration and "
             "photoplethysmography heart rate data derived from a consumer wearable device,\" _Sleep_, vol. 42, no. 12, "
             "art. zsz180, 2019, doi: 10.1093/sleep/zsz180.",
    "guillot": "A. Guillot, F. Sauvet, E. H. During, and V. Thorey, \"Dreem Open Datasets: Multi-scored sleep datasets "
               "to compare human and automated sleep staging,\" _IEEE Trans. Neural Syst. Rehabil. Eng._, vol. 28, "
               "no. 9, pp. 1955–1965, 2020, doi: 10.1109/TNSRE.2020.3011181.",
    "ke": "G. Ke _et al._, \"LightGBM: A highly efficient gradient boosting decision tree,\" in _Proc. Adv. Neural "
          "Inf. Process. Syst. (NeurIPS)_, 2017, pp. 3146–3154.",
    "vanderbles": "A. M. van der Bles, S. van der Linden, A. L. J. Freeman, and D. J. Spiegelhalter, \"The effects of "
                  "communicating uncertainty on public trust in facts and numbers,\" _Proc. Natl. Acad. Sci. USA_, "
                  "vol. 117, no. 14, pp. 7672–7683, 2020, doi: 10.1073/pnas.1913678117.",
    "sleepedf": "B. Kemp, A. Zwinderman, B. Tuk, H. Kamphuisen, and J. Oberyé, \"Sleep-EDF Database Expanded "
                "(version 1.0.0),\" PhysioNet, published Oct. 24, 2013, doi: 10.13026/C2X676.",
    "kemp2000": "B. Kemp, A. H. Zwinderman, B. Tuk, H. A. C. Kamphuisen, and J. J. L. Oberyé, \"Analysis of a "
                "sleep-dependent neuronal feedback loop: The slow-wave microcontinuity of the EEG,\" _IEEE Trans. "
                "Biomed. Eng._, vol. 47, no. 9, pp. 1185–1194, 2000, doi: 10.1109/10.867928.",
    "ucddb": "W. McNicholas, L. Doherty, S. Ryan, J. Garvey, P. Boyle, and E. Chua, \"St. Vincent's University Hospital / "
             "University College Dublin Sleep Apnea Database (version 1.0.0),\" PhysioNet, published Oct. 9, 2007, "
             "doi: 10.13026/C26C7D.",
    "goldberger": "A. L. Goldberger _et al._, \"PhysioBank, PhysioToolkit, and PhysioNet: Components of a new "
                  "research resource for complex physiologic signals,\" _Circulation_, vol. 101, no. 23, "
                  "pp. e215–e220, 2000, doi: 10.1161/01.CIR.101.23.e215.",
    "pollard": "T. Pollard _et al._, \"PhysioNet as a global platform for biomedical research,\" _Nature Health_, "
               "vol. 1, no. 8, pp. 792–795, 2026, doi: 10.1038/s44360-026-00096-z.",
    "hmc": "D. Alvarez-Estevez and R. M. Rijsman, \"Inter-database validation of a deep learning approach for "
           "automatic sleep scoring,\" _PLoS ONE_, vol. 16, no. 8, art. e0256111, 2021, "
           "doi: 10.1371/journal.pone.0256111.",
    "hmcdata": "D. Alvarez-Estevez and R. M. Rijsman, \"Haaglanden Medisch Centrum sleep staging database "
               "(version 1.1),\" PhysioNet, 2022, doi: 10.13026/t79q-fr32.",
    "malhotra": "A. Malhotra _et al._, \"Performance of an automated polysomnography scoring system versus "
                "computer-assisted manual scoring,\" _Sleep_, vol. 36, no. 4, pp. 573–582, 2013, doi: 10.5665/sleep.2548.",
    "choo": "B. P. Choo _et al._, \"Benchmarking performance of an automatic polysomnography scoring system in a population "
            "with suspected sleep disorders,\" _Front. Neurol._, vol. 14, art. 1123935, 2023, "
            "doi: 10.3389/fneur.2023.1123935.",
    "minwage": "Asgari Ücret Tespit Komisyonu, \"Asgari Ücret Tespit Komisyonu Kararı (Karar No. 2025/1),\" "
               "_T.C. Resmî Gazete_, no. 33119, Dec. 26, 2025 (2026 minimum wage, gross 33,030 TL per month).",
    "sgk": "\"5510 sayılı Sosyal Sigortalar ve Genel Sağlık Sigortası Kanunu,\" Art. 81 (premium rates), and \"4447 "
           "sayılı İşsizlik Sigortası Kanunu,\" Art. 49, _T.C. Resmî Gazete_, as amended, in force 2026.",
    "tuik": "Türkiye İstatistik Kurumu (TÜİK), \"Kazanç Yapısı İstatistikleri, 2023,\" Haber Bülteni, Dec. 25, 2024 "
            "(reference month November 2023). "
            "[Online]. Available: https://data.tuik.gov.tr (accessed Dec. 13, 2026).",
    "minwage23": "Asgari Ücret Tespit Komisyonu, \"Asgari Ücret Tespit Komisyonu Kararı (Karar No. 2023/1),\" "
                 "_T.C. Resmî Gazete_, no. 32231, Jun. 24, 2023 (minimum wage from 1 Jul. 2023, gross 13,414.50 TL "
                 "per month).",
}


def appendix_a(R):
    R.h2("Appendix A – User manual")
    R.p("**Purpose and intended use.** Sleep Report Card is a research prototype for exploring sleep recordings. It is "
        "not a medical device and must not be used for diagnosis or treatment. Its ranges and labels were validated on "
        "public data of adults (healthy, drug study, sleep-disordered breathing); in a new laboratory the absolute "
        "values can be shifted by about 20 minutes of total sleep time.", align="justify")
    R.p("**Who should use it.** Sleep researchers and laboratory staff who already record polysomnography and want a "
        "quick, labelled summary of a night. The user needs to know the lights-off time and the channel names of the "
        "recording; no knowledge of Python beyond running a command is needed.", align="justify")
    R.h3("A.1  Requirements and set-up")
    R.p("{tab:mreq} lists what is needed to run the product.")
    R.table(["Item", "Requirement"], [
        ["Computer", "Windows, macOS or Linux laptop; 8 GB RAM is enough (15.4 s per night, T6); about 1 GB free disk"],
        ["Software", "Python 3.12; the exact library versions are pinned in pyproject.toml"],
        ["Network", "Only for installation; the analysis runs offline and sends nothing (T10)"],
        ["Input file", "EDF or EDF+ with one EEG channel (Fpz-Cz or a similar frontal derivation) and one horizontal "
                       "EOG channel, sampled at 80 Hz or more"],
        ["Session information", "Lights-off time from the laboratory log (lights-on time optional)"],
    ], [2.6, 7.6], caption="Requirements for running the product", key="mreq", size=9.5)
    R.bullets(["Download the repository and open a terminal in the project folder.",
               "Optional but recommended: create a virtual environment (python -m venv .venv, then activate it).",
               "Install: pip install -e .[app]  (installs the sleeprc command and the page).",
               "Check the installation: sleeprc --help lists the commands report, compare and calibrate."])
    R.h3("A.2  Scoring one night")
    R.bullets(["Run: sleeprc report night.edf --lights-off 23:20 -o night.json  (add --lights-on 07:05 if known).",
               "If the channels have other names, give them before the command word: sleeprc --eeg \"EEG C4-A1\" --eog "
               "\"E1-E2\" report night.edf --lights-off 23:20 -o night.json.",
               "If the file has no physical calibration (amplitudes in raw units), add --rescale before the command word.",
               "The command prints the report and writes night.json; a typical night takes 15–30 s, most of it "
               "loading the models.",
               "Open the page: streamlit run app/app.py; the browser opens. Upload night.json in the sidebar, or "
               "choose an example to try the page without a recording."])
    R.h3("A.3  Reading the report card")
    R.p("{tab:mcard} explains each element of the report card shown in {fig:ui}.")
    R.table(["Element on the page", "What it means"], [
        ["Intended-use line (top)", "Reminder that the product is a research prototype, not a medical device"],
        ["File line", "File, rules version (for example rules-v3.1-2026-12-13) and schema version: quote these when "
                      "reporting results"],
        ["Window line", "Recording start and analysed window in minutes (lights-off to 30 min after the last sleep)"],
        ["Hard-night warning (information box)", "The stage probabilities of this night are unusually uncertain; stage "
                                          "percentages in particular may be off"],
        ["Value and 90% range (each metric)", "The estimate and the range that held the expert value in 90% of "
                                            "development nights"],
        ["✔ Reliable (green)", "The range is narrower than a healthy person's night-to-night change; the value can "
                              "be reported with its range"],
        ["⚠ Interpret with caution (orange)", "The range is wider than that change; use only for group comparisons"],
        ["– Not eligible for a label (grey)", "The error is too large compared with the metric itself; do "
                                             "not report the value"],
        ["Hypnogram", "Estimated stage of each 30-s epoch; for orientation, not for epoch-level analysis"],
    ], [3.4, 6.8], caption="Elements of the report card", key="mcard", size=9.5)
    R.p("Reading the report: TST and SE carry reliability labels derived from the development data, which may not "
        "hold in every population (Section 7.2); validate and calibrate locally before interpreting absolute values. "
        "Read REM % and N3 % with caution; SOL and WASO are not eligible.", align="justify")
    R.h3("A.4  Comparing two nights of one person")
    R.bullets(["Run: sleeprc compare A.edf B.edf --lights-off-a 23:20 --lights-off-b 23:53 -o pair.json (the change "
               "is B minus A).",
               "The page shows both report cards and, for each metric, the change with a group reference: the mean "
               "change and its 95% interval in the 22-person drug-study pilot.",
               "The group reference is not this person's change. Individual two-night changes have not been "
               "validated (Section 7.3), so do not conclude that one person's sleep changed from one pair of nights."])
    R.h3("A.5  Calibrating at a new laboratory (experimental)")
    R.bullets(["Choose about 15 nights that your experts have already scored (archive) or score 15 new nights.",
               "Run the tool on each night without --site and note its values.",
               "Make a CSV file with the columns night, metric, estimate, expert, one row per night and metric "
               "(for example: N01,TST,402.5,388.0).",
               "Run: sleeprc calibrate local.csv -o site.json. The file stores the mean offset of each metric and "
               "the number of nights.",
               "Add --site site.json before the command word in every later report or compare; the report then states "
               "that a site calibration was applied and widens the range by √(1 + 1/k).",
               "Fewer than 15 nights gives a warning; with 5 nights the offset was clearly less accurate (Section 7.3). "
               "This procedure is a recommendation tested on one hospital, not a validated method."])
    R.h3("A.6  Output file")
    R.p("{tab:mjson} describes the main fields of the JSON report.")
    R.table(["Field (JSON)", "Content"], [
        ["rules_version, schema_version, library_version", "Versions that produced the report; needed to reproduce it"],
        ["input", "File name, recording start and channels used (delete the file path before sharing)"],
        ["window, quality", "Analysed window in epochs and minutes; quality result and reasons if withheld"],
        ["night_difficulty", "Mean stage uncertainty, threshold 0.6051 and the hard-night flag"],
        ["metrics", "For each of TST, SE, SOL, WASO, REM, N3: value, unit, range90, half_width, within_person_sd, "
                    "label and label_text"],
        ["hypnogram", "One stage per 30-s epoch"],
        ["change (compare only)", "For each metric: validated (false), group reference and text"],
    ], [3.8, 6.4], caption="Main fields of the JSON report", key="mjson", size=9.5)
    R.p("The JSON file can be read by any statistics program. The ranges and labels depend on the rules version: "
        "reports made with different rules versions should not be pooled.", align="justify")
    R.h3("A.7  Messages and troubleshooting")
    R.p("{tab:msgs} lists the messages the product can show and what to do about each.")
    R.table(["Message", "Meaning and what to do"], [
        ["No report: … channel '…' not found; available: […]", "Give the right channel names with --eeg / --eog."],
        ["No report: … sampling rate … Hz is below the 80 Hz this stager needs", "The recording is sampled too slowly; "
                                                                                 "it cannot be scored."],
        ["No report: … is not a valid EDF file", "The file is damaged or not EDF; export it again from the PSG system."],
        ["Recording quality is insufficient: analysis window shorter than 3 h", "Check the lights-off time; the night "
                                                                                "is too short."],
        ["… typical amplitude … µV is outside 2–300 µV", "Wrong units or wrong channel; for files without calibration "
                                                          "use --rescale."],
        ["… % of epochs are flat, saturated or artefactual", "Electrode problem during the night; no report is given."],
        ["No lights-off time given", "The window starts at the recording start; SOL, SE and WASO include wake before "
                                     "bedtime."],
        ["Site calibration uses fewer than 15 nights", "The offset may be off by about 10 min; add more local nights."],
    ], [4.6, 5.6], caption="Messages of the product", key="msgs", size=9.5)
    R.h3("A.8  Maintenance and updates")
    R.bullets(["Keep the installed versions: an upgrade of numpy, scipy, LightGBM or YASA can change the numbers.",
               "A new rules version (for example after a new calibration) is a new tag in the repository; record the "
               "rules version with every result.",
               "Report a wrong or unclear message as an issue in the repository, with the message text and the rules "
               "version (not the recording)."])
    R.p("**Safety warnings.** Do not use the report to decide on treatment or medication. Recordings are health data: "
        "process them only on your own computer and remove the file path from the JSON before sharing it.",
        align="justify")


def appendix_bd(R):
    R.h2("Appendix B – Source code")
    R.p("Repository: https://github.com/Ringodono/sleep-prestudy (public). "
        "Tests: python -m pytest (25 tests). {tab:tree} shows the repository structure.")
    R.table(["Folder / file", "Content"], [
        ["sleeprc/", "The library: edf.py (reader), quality.py (gate), features.py, stager.py, metrics.py, report.py "
                     "(trust layer and JSON), rules_v3.py (frozen numbers), site.py (calibration), __main__.py (CLI)"],
        ["app/", "Streamlit page (app.py) and JSON reading layer (reading.py)"],
        ["models/", "Frozen LightGBM models (window finder v3, night-normalised stager v2)"],
        ["src/", "Validation workbench: downloads, v3_baseline.py, v3_window.py, v3_stager.py, dod_run.py, "
                 "hmc_run.py, error-mode and calibration analyses"],
        ["scripts/", "freeze_v3.py (generates rules_v3.py), requirements_tests.py (R9–R11), c7_timing.py, "
                     "proportional_bias.py, hmc_calibration_joint.py"],
        ["tests/", "pytest suite: quality gate, metrics, interface reading, regressions"],
        ["docs/", "Rules and protocol, test plans, reports, wording, usability, definitions; this report's sources"],
    ], [2.2, 8.0], caption="Repository structure", key="tree", size=9.5)
    R.h2("Appendix D – Raw test data")
    R.p("{tab:data} lists the result file behind each test; every file is produced by a script in the repository.")
    R.table(["Test", "Result file(s) in the repository"], [
        ["Leakage baseline, window and stager selection", "results/v3_baseline.txt, v3_window.txt, v3_stager.txt"],
        ["Per-night errors (4 datasets)", "results/per_night_v3.csv"],
        ["DOD-O (T1–T3, hard night, calibration)", "results/dodo/C3_M2_EOG1mEOG2/score.txt; run 1 (invalid): "
                                                   "results/dodo/run1_INVALID_alignment/"],
        ["HMC (T1–T3, confusion, calibration)", "results/hmc/score.txt, score_nights_v3.csv, calibration_joint.txt"],
        ["Drug study (T4)", "results/v3_telemetry.txt"],
        ["Usability (T5)", "docs/usability/C6_Administrator_Guide__and_Recording_Table_RESULTS.docx"],
        ["Speed (T6)", "results/c7_timing_8gb.txt, results/c7_timing.txt; results/hmc/blind_summary.csv"],
        ["R9–R11 (T8–T10)", "results/requirements_tests.txt"],
        ["Proportional bias and coverage (Section 7.3)", "results/proportional_bias_v3.txt"],
        ["Error modes, nights needed", "results/v3_error_modes.txt, v3_calibration_k.txt"],
    ], [3.6, 6.6], caption="Raw test data", key="data", size=9.5)
