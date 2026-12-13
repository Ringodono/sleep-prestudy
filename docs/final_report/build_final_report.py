"""Build the final technical report (Team01_FinalReport.docx) on the course template.
Run from the repo root:  .venv\\Scripts\\python.exe -I docs/final_report/build_final_report.py [template.docx]
Every number comes from the repository's results files (see the 'Source' notes and Appendix D)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
HTML = "--html" in sys.argv
if HTML:  # same content as a web page (MathML equations, figures as files)
    from html_helpers import ORANGE, NAVY, GREY, TEAL, Report, cases, frac, nary, paren, sqrt, sub, txt, v  # noqa: E402
else:
    from docx_helpers import ORANGE, NAVY, GREY, TEAL, Report, cases, frac, nary, paren, sqrt, sub, txt, v  # noqa: E402
from report_content import REFS  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
TEMPLATE = Path(ARGS[0]) if ARGS else Path.home() / "Downloads/Interdisciplinary_Design_Project_Final_Report_Template (1).docx"
OUT = HERE / ("html/index.html" if HTML else "Team01_FinalReport.docx")
FIG = HERE / "fig"
IMG = ROOT / "docs/reports/img"

FIGS = ["arch", "comp", "ui", "withheld", "bias", "ba", "conf", "calk", "prop"]
TABS = ["obj", "req", "chg", "std", "rel", "conc", "dm", "blocks", "decide", "model", "gate", "metrics", "rules", "json", "example", "tools", "prob",
        "setup", "tests", "indep", "cover", "prop", "usab", "trace", "haz", "safety", "cost", "labour", "opcost", "adopt", "time", "contrib", "risk", "ai", "achieve",
        "app", "mreq", "mcard", "mjson", "msgs", "tree", "data"]

R = Report(TEMPLATE)
R.refs_db, R.fig_keys, R.tab_keys = REFS, FIGS, TABS
p, h1, h2, h3, table, bullets, box = R.p, R.h1, R.h2, R.h3, R.table, R.bullets, R.box

# =========================================================================================== cover
p("Software Engineering   Industrial Engineering   Biomedical Engineering   Molecular Biology and Genetics", size=11,
  color=NAVY, bold=True, align="center", after=4)
p("Interdisciplinary Design Project", size=20, color=NAVY, bold=True, align="center", after=2)
p("Final Project Technical Report", size=13, color=ORANGE, bold=True, align="center", after=2)
p("Sleep Report Card: Nightly Sleep Metrics that State How Far They Can Be Trusted", size=12, color=NAVY,
  italic=True, align="center", after=10)
table(["Item", "Details"], [
    ["Project title", "Sleep Report Card: Nightly Sleep Metrics that State How Far They Can Be Trusted"],
    ["Team number / name", "Group 1 (Team01)"],
    ["Product type", "Software-only"],
    ["Supervisor", "Prof. Naim Mahmood Musleh AJLOUNI"],
    ["Course code and term", "Interdisciplinary Design Project, 1400411003 (Monday 12:00), Fall 2026"],
    ["Submission date", "13 December 2026 (Week 13)"],
    ["Repository link", "https://github.com/Ringodono/sleep-prestudy (public). "
                        "Rules tags: rules-v3-2026-12-09 (frozen, tested), rules-v3.1-2026-12-13 (product default)"],
], [2.2, 6.0], first_col_bold=True)
table(["Team member (full name)", "Student ID", "Discipline", "Main responsibility in the project"], [
    ["Erin Su ÖZ", "230504010", "SE", "Software and Data Lead, team coordinator: staging, trust-layer library (F1–F7), "
                                      "validation workbench (F9), leakage audit, v3"],
    ["Ömer Altan ÜNAL", "230504052", "SE", "Integration and Interface Lead: Streamlit report page (F8), JSON reading layer, "
                                           "packaging, test set-up"],
    ["Esma Sultan DOĞAN", "230502301", "IE", "Systems Lead: measurement analysis, decision rules (F6, F7), test design, "
                                             "proportional-bias analysis, schedule"],
    ["Meva Amine YILDIZ", "230506007", "BME", "Human Factors Lead: metric definitions, label wording, usability test (C6), "
                                              "safe-wording checklist (C8)"],
    ["Atakan Eren ERDİNÇ", "220505020", "MBG", "Biology Lead: drug-test hypotheses, C5 metric selection, sleep biology "
                                               "and error mechanisms"],
], [2.3, 1.3, 1.1, 5.5])
p("The team has no Electrical or Computer Engineering student; the computer-engineering functions are covered by the two "
  "Software Engineering (SE) members, and no electrical subsystem exists because the product reads files from existing "
  "devices. IE = Industrial Engineering, BME = Biomedical Engineering, MBG = Molecular Biology and Genetics.",
  size=9.5)

def sig(key, h=1.1, maxw=4.0):
    """Signature picture for a table cell (fig/sig_<key>.png, not in the public repository); the name if absent."""
    f = FIG / f"sig_{key}.png"
    return f"IMG:{f}|{h}|{maxw}" if f.exists() else ""


# =========================================================================================== declaration
h1("", "Declaration of Originality")
p("We, the undersigned, declare that this report and the product it describes are our own work. All material taken from "
  "other sources, including figures, code, circuit designs and text, has been acknowledged and referenced. Any use of "
  "software tools, including AI tools, is described in Section 10.4.")
table(["Name", "Student ID", "Signature", "Date"],
      [[n, i, sig(k), "13/12/2026"] for n, i, k in (("Erin Su ÖZ", "230504010", "erin"),
                                                     ("Ömer Altan ÜNAL", "230504052", "omer"),
                                                     ("Esma Sultan DOĞAN", "230502301", "esma"),
                                                     ("Meva Amine YILDIZ", "230506007", "meva"),
                                                     ("Atakan Eren ERDİNÇ", "220505020", "atakan"))], [3, 2, 3, 2])

# =========================================================================================== abstract
h2("Abstract")
box("Sleep researchers who score polysomnography (PSG) nights automatically must decide which nightly numbers are accurate "
    "enough to report, but automatic stagers give accuracy only for groups of nights. We built Sleep Report Card, a "
    "software-only research prototype that reads one EDF night (one EEG and one EOG channel) and returns six nightly "
    "metrics, each with a 90% range and a fixed-rule trust label (reliable, interpret with caution, not eligible), plus "
    "a hard-night warning, a quality gate and a two-night comparison. A Python library averages a night-normalised "
    "LightGBM model with the open YASA stager; a Streamlit page displays the versioned JSON report. Design choices were "
    "made by nested cross-validation on three development datasets after a leakage audit of our own pilot; the rules "
    "(v3) were frozen before two independent tests. On 55 apnoea patients scored by five experts (DOD-O), stage "
    "agreement was 0.839 against 0.806 for a single expert and the total-sleep-time error SD (32.4 min) matched the "
    "experts' spread (33.0 min), but a constant bias (+17.5 min) failed the ±10 min target. In a new hospital (HMC, 151 "
    "patients) the bias was −18.9 min. Calibration with 15 locally scored nights "
    "made total sleep time pass all three criteria together in 67% of random draws. All malformed files were rejected, a night "
    "takes about 15 s on an 8 GB laptop, and 8 of 10 first-time users read the report correctly. Group-level changes "
    "agree well; individual two-night changes are not validated, and absolute values need local calibration.", size=10.5)
p("**Keywords:** sleep staging; polysomnography; measurement uncertainty; trust labels; external validation; "
  "human factors", size=10.5)

# =========================================================================================== TOC and lists
h1("", "Table of Contents")
R.toc()
h2("List of Figures")
R.caption_list("Figure")
h2("List of Tables")
R.caption_list("Table")
h2("List of Abbreviations")
table(["Abbreviation", "Meaning"], [
    ["AASM", "American Academy of Sleep Medicine (scoring rules)"], ["C1–C8", "Success criteria (Assignment 1)"],
    ["CI", "Confidence interval"], ["CLI", "Command-line interface"], ["CV", "Cross-validation"],
    ["DOD-H / DOD-O", "Dreem Open Datasets, healthy / obstructive apnoea"],
    ["EDF", "European Data Format (signal file)"], ["EEG / EOG / EMG", "Electro-encephalogram / -oculogram / -myogram"],
    ["HMC", "Haaglanden Medisch Centrum sleep staging database"], ["JSON", "JavaScript Object Notation (report file)"],
    ["N1, N2, N3, REM, W", "Sleep stages (light, intermediate, deep, rapid eye movement) and wake"],
    ["PSG", "Polysomnography"], ["R1–R13", "Requirements (Assignment 2)"],
    ["R&K", "Rechtschaffen and Kales scoring manual (1968)"], ["SD", "Standard deviation"],
    ["SE", "Sleep efficiency (metric) or Software Engineering (discipline), by context"],
    ["SOL", "Sleep onset latency"], ["TST", "Total sleep time"], ["UCDDB", "St. Vincent's / UCD Sleep Apnea Database"],
    ["WASO", "Wake after sleep onset"], ["WCAG", "Web Content Accessibility Guidelines"],
], [2.5, 7.5], size=10)

# =========================================================================================== 1 Introduction
h1("1", "Introduction")
h2("1.1  Background and real need")
p("Sleep is measured by polysomnography: EEG, eye movements (EOG) and other signals recorded overnight and scored in "
  "30-second epochs as wake, N1, N2, N3 or REM {cite:aasm}. The scored night gives the numbers sleep studies report: total "
  "sleep time (TST), sleep efficiency (SE), sleep onset latency (SOL), wake after sleep onset (WASO) and the shares of REM "
  "and deep (N3) sleep {cite:ohayon}. Visual scoring is slow, so researchers increasingly use automatic stagers; open "
  "tools now match human epoch accuracy (median 87.5% on 585 held-out nights) {cite:vallat}.", align="justify")
p("The **apparent need** is a more accurate stager. The evidence points elsewhere. Human scorers agree on about 83% of "
  "epochs but only on 63% of N1 and 67% of N3 {cite:rosenberg}, so stage-based metrics are less certain than total sleep "
  "time; consumer devices detect sleep well but wake less reliably, and their stages are inconsistent {cite:chinoy}; and validation "
  "frameworks report accuracy as group bias and limits of agreement {cite:menghini, bland86}, not for the one number a "
  "researcher is about to report. Users can trust a device's nightly numbers more than validated measurements and act on them "
  "{cite:baron}. The **real need** is therefore to know which automatically produced nightly numbers, and which "
  "differences between nights, are accurate enough to report.", align="justify")
p("What we learned during the build sharpened this need: the same frozen tool had a total-sleep-time bias of +17.5 min "
  "in apnoea patients and −18.9 min in a new hospital, while its night-to-night error spread stayed at the level of the "
  "disagreement between human experts (Section 7). A researcher cannot see this from an accuracy figure; the trust layer "
  "makes it visible.", align="justify")
h2("1.2  Problem statement")
box("Sleep researchers who score PSG recordings automatically need a way to see, for each nightly number and for each "
    "difference between two nights, whether its uncertainty is small enough for the comparison they intend to report, "
    "because current tools give accuracy only for groups of nights; the solution must work from an existing EDF file on "
    "an ordinary laptop and must make no medical claim.")
h2("1.3  Aim and objectives")
p("**Aim:** deliver a software prototype that turns one EDF night into a report in which every number states how far it "
  "can be trusted, and prove by testing on public data whether those statements hold.")
p("The objectives and the success criteria each one serves are listed in {tab:obj}.", align="justify")
table(["#", "Objective", "Linked criterion / requirement"], [
    ["O1", "TST and SE agree with expert scoring: |bias| ≤ 10 min and ≤ 2 points, error SD below the within-person SD.",
     "C1 / R1"],
    ["O2", "Every metric gets a 90% range that holds 80–95% of expert values, and a label from a fixed rule that holds out "
           "of sample (≥ 85% of nights within the night-to-night SD for 'reliable' metrics).", "C3, C4 / R3, R4"],
    ["O3", "A night is reported in ≤ 60 s from file to screen, and unsuitable files are rejected with a clear message.",
     "C7 / R7, R10"],
    ["O4", "8 of 10 first-time users read the labels correctly, and the report makes no medical claim.",
     "C6, C8 / R6, R8, R9"],
    ["O5", "Individual two-night changes are shown only where their detection is validated; otherwise a labelled group "
           "reference.", "C5 / R5"],
], [0.6, 7.0, 2.4], caption="Objectives and the criteria they serve", key="obj")
h2("1.4  Product type and scope")
box("**Product type: software-only.** No hardware or firmware is built; the input is an EDF file exported by an existing "
    "PSG system (instructor feedback on Assignment 1: state the type as one of the three categories).\n"
    "**In scope:** a Python library (EDF in, versioned JSON report out) with quality gate, analysis window, staging, six "
    "metrics, 90% ranges, trust labels, hard-night warning, two-night comparison and optional local calibration; a "
    "Streamlit page that displays the report; a validation workbench that recomputes every result on public data.\n"
    "**Out of scope:** diagnosis and any disease claim; clinical use; new recordings of people; devices, Bluetooth or "
    "firmware; cloud hosting and user accounts; wrist-device input (a stretch goal that was not built).")
h2("1.5  Report outline")
p("Section 2 states the requirements and how they changed; Section 3 the theory and related work; Section 4 the concept "
  "choice. Section 5 describes the design of each software block, Section 6 how it was built and which problems were "
  "solved, and Section 7 the tests and their results against every requirement. Sections 8–10 cover safety and ethics, "
  "cost and teamwork, and Section 11 the conclusions. Appendix A is the user manual. The structure follows the steps of the engineering design process {cite:khandani}.", align="justify")

# =========================================================================================== 2 Requirements
h1("2", "Requirements and Success Criteria")
p("The requirement specification of Assignment 2 is carried forward unchanged in its IDs; changes after Week 8 are in "
  "{tab:chg}. Every requirement has a test in Section 7 ({tab:tests}).", align="justify")
h2("2.1  Final requirement specification")
p("{tab:req} gives the final requirements with their targets, priority and the test that verifies each.", align="justify")
table(["ID", "Requirement", "Metric and target", "Priority", "Verification (test)"], [
    ["R1", "TST and SE agree with expert scoring (C1).", "|bias| ≤ 10 min, ≤ 2 points; error SD < within-person SD "
                                                          "(53.4 min, 9.9 points)", "Must", "Test T1"],
    ["R2", "The per-night correction removes the bias of weak metrics (C2).", "|bias| ≤ 3 min or ≤ 1 point", "Should "
                                                                                                         "(removed)", "—"],
    ["R3", "Each metric's 90% range holds the expert value at its stated rate (C3).", "Coverage 85–95% (nested), "
                                                                                     "80–95% (external)", "Must", "Test T2"],
    ["R4", "The 'reliable' label follows a fixed rule and holds out of sample (C4).", "≥ 85% of nights within the "
                                                                                     "within-person SD", "Must", "Test T3"],
    ["R5", "Two-night changes measured to the right size; individual changes only where validated (C5).",
     "(a) change bias ≤ 10 min / 2 points; (b) ≥ 5 meaningful changes, ≥ 50% caught, ≤ 2 false", "Should", "Test T4"],
    ["R6", "A first-time user draws the right conclusion (C6).", "≥ 8 of 10 correct within 3 min", "Should", "Test T5"],
    ["R7", "One night reported quickly on a standard laptop (C7).", "≤ 60 s file to screen", "Must", "Test T6"],
    ["R8", "The report makes no medical claim (C8).", "0 disease names, thresholds, medical prompts or accuracy claims",
     "Must", "Inspection T7"],
    ["R9", "Labels do not rely on colour alone; text readable.", "100% labels with text + icon; contrast ≥ 4.5:1",
     "Must", "Inspection T8"],
    ["R10", "Unsuitable files rejected with a clear message.", "100% of 10 malformed files", "Must", "Test T9"],
    ["R11", "Recordings stay on the user's computer.", "0 files kept or sent", "Must", "Test T10"],
    ["R12", "No composite sleep score and no time-in-bed target.", "0 shown", "Should", "Inspection T11"],
    ["R13", "Accepts standard EDF/EDF+ with one EEG + one EOG channel, not tied to one PSG vendor.", "100% of valid files from ≥ 2 sources",
     "Must", "Test T12"],
], [0.5, 3.4, 3.1, 1.0, 1.4], caption="Final requirement specification (IDs as in Assignment 2)", key="req", size=9.5)
p("Priority: Must = the product fails without it; Should = important but negotiable. The within-person SD is the "
  "night-to-night variation of the same healthy person (Equation 4).", size=9.5)
h2("2.2  Requirement change log since Assignment 2")
table(["ID", "Change", "Reason and evidence"], [
    ["R2", "Removed (correction switched off in v3)", "On both development hospitals the Sleep-EDF-trained correction "
           "created a +14 to +20 min TST bias; without it the bias was +0.8 and +1.0 min (results/no_correction.txt). A "
           "correction that moves estimates away from the expert consensus cannot be kept."],
    ["R3, R4", "Ranges re-derived (v3) from three development datasets", "A leakage audit found that the pilot's "
               "Sleep-EDF ranges were measured with a window the product cannot know (Section 6.3). The v3 half-widths "
               "come from out-of-fold errors on Sleep-EDF, UCDDB and DOD-H with equal weight; Sleep-EDF-only widths "
               "covered 100% of DOD-H nights, above the 95% limit."],
    ["R3, R4 (tests)", "Two independent tests added (DOD-O, HMC); the single UCDDB run moved to development", "UCDDB "
               "and DOD-H were used while building v3, so they no longer test it. DOD-O (55 patients, 5 scorers) and HMC "
               "(151 patients, new hospital) were planned and approved before download (Section 7.1)."],
    ["R5", "Group reference re-derived for v3 (rules v3.1, 13 Dec)", "v3 had carried over the v2 group reference "
           "(TST +22.8 min) without re-deriving it; v3.1 uses the v3 values (+22.0 min, results/v3_telemetry.txt). "
           "Every tested number is unchanged, which an automated test checks, so the results of v3 apply to v3.1."],
    ["R7", "Verified on an 8 GB laptop and the 32 GB team PC", "First timed on the team PC only (one file, 206 files "
           "for the pipeline); on 13 December file-to-screen was timed on 10 nights on an 8 GB laptop (Ömer): typical "
           "15.4 s, worst 26.5 s."],
    ["R9", "Icons added to labels", "The first inspection found text-only labels; check mark, warning sign and dash "
           "added on 12 December (Section 6.3)."],
    ["R13", "Wrist CSV and EEG-only input dropped", "Stretch goals; not built in the four build weeks."],
], [1.2, 3.0, 6.0], caption="Requirement change log", key="chg", size=9.5)
h2("2.3  Constraints and applicable standards")
p("{tab:std} lists the constraints and the standards that shaped the design.", align="justify")
table(["Constraint or standard", "How it affected the design"], [
    ["Time: four build weeks (Weeks 10–13)", "Core first (library, report, validation); wrist input, REST API dropped."],
    ["Cost: 0 TL", "Open-source software, public datasets, team laptops (Section 9)."],
    ["Hardware: ordinary laptop", "Feature-based LightGBM instead of a deep network; ≤ 60 s per night (R7)."],
    ["AASM scoring manual v3 {cite:aasm}", "Stage and metric definitions; R&K stages 3 + 4 mapped to N3."],
    ["FDA General Wellness guidance {cite:fda}; EU MDR 2017/745 recital 19 {cite:mdr}; Turkish medical device "
     "regulation {cite:titck}", "Intended purpose stated as research and well-being; no disease, threshold, medical prompt "
                                 "or accuracy claim (R8); intended-use line on screen."],
    ["WCAG 2.1, SC 1.4.1 and 1.4.3 {cite:wcag}", "Labels carry text and an icon besides colour; text contrast ≥ 4.5:1 "
                                                 "(R9)."],
    ["IEC 62366-1 usability engineering {cite:iec62366}", "Used as guidance (not certification): user profile, "
                                                         "formative wording check, summative test with first-time users "
                                                         "(C6)."],
    ["KVKK, Law No. 6698 {cite:kvkk}", "Sleep recordings are health data: local processing only, nothing kept (R11); "
                                        "usability test collects no personal data."],
], [4.2, 6.0], caption="Constraints and applicable standards", key="std", size=9.5)

# =========================================================================================== 3 Background
h1("3", "Background and Related Work")
h2("3.1  Underlying theory")
p("**Sleep staging and nightly metrics.** Each 30-second epoch receives one stage. With the analysis window running from "
  "lights-off to its end, and stage probabilities P(stage) per epoch, the library computes the expected metrics "
  "(epochs are 0.5 min):", align="justify")
R.equation(v("TST") + txt(" = 0.5 ") + nary("∑", v("e"), paren(txt("1 − ") + sub(v("P"), txt("W,") + v("e"))))
           + txt("   [min]"))
R.equation(v("SE") + txt(" = ") + frac(v("TST"), sub(v("T"), txt("window"))) + txt(" × 100   [%]"))
R.equation(v("REM%") + txt(" = ") + frac(txt("0.5 ") + nary("∑", v("e"), sub(v("P"), txt("REM,") + v("e"))), v("TST"))
           + txt(" × 100   (N3% likewise)"))
p("SOL is the time from lights-off to the first epoch most likely to be sleep, and WASO the wake between the first and "
  "last sleep epoch; definitions follow the AASM manual and the BME definition sheet {cite:aasm}.", align="justify")
p("**Agreement and natural variation.** Agreement with the expert is summarised by the bias and the SD of the error, and "
  "by Bland–Altman limits of agreement {cite:bland86, bland99}. A number is only useful for comparing nights if its error "
  "is small against how much the same person varies from night to night. With d the difference between two nights of the "
  "same healthy person, the within-person SD is", align="justify")
R.equation(sub(v("SD"), txt("within")) + txt(" = ") + frac(v("SD") + paren(v("d")), sqrt(txt("2"))))
p("**90% range and label.** For each metric the half-width h is the conformal 90% quantile of absolute out-of-fold "
  "errors {cite:vovk}; the range is estimate ± h. The folds are person-wise, but the quantile treats the nights of one "
  "person as independent; Section 7.3 gives person-clustered coverage intervals for Sleep-EDF. A conformal quantile "
  "guarantees 90% coverage only for new nights that are exchangeable with the calibration nights. Here the quantile is "
  "pooled over three datasets with equal weight, nights of one person are not independent, and new populations differ, "
  "so 90% is a design target whose coverage is measured, not guaranteed. For the reliable metrics TST and SE it "
  "was 81–100% on the development datasets and 75–81% on the independent tests; the caution metrics ranged more "
  "widely, down to 64% for N3 in HMC (Section 7.3). The trust label follows a fixed rule (BME wording, IE decision rule):",
  align="justify")
R.equation(txt("label = ") + cases([txt("not eligible,  if ") + sub(v("SD"), txt("within")) + txt(" ≥ mean"),
                                     txt("reliable,  if ") + v("h") + txt(" ≤ ") + sub(v("SD"), txt("within")),
                                     txt("interpret with caution,  otherwise")]))
p("**Two-night change.** A difference is reported as an individual change only above a threshold built from healthy "
  "two-night data, and only for metrics whose detection is validated (C5):", align="justify")
R.equation(sub(v("Δ"), txt("min")) + txt(" = 1.96 × SD") + paren(sub(v("e"), txt("night 2")) + txt(" − ")
                                                                  + sub(v("e"), txt("night 1"))))
p("**Uncertainty of a night and site calibration.** The hard-night warning uses the mean entropy of the stage "
  "probabilities; a recording above the 80th percentile of Sleep-EDF nights (0.6051) is flagged. Site calibration "
  "subtracts the mean offset of k locally scored nights and widens the range for the uncertainty of that offset:",
  align="justify")
R.equation(v("H") + txt(" = −") + nary("∑", v("s"), sub(v("P"), v("s")) + txt(" ln ") + sub(v("P"), v("s")))
           + txt(",      ") + sub(v("h"), txt("site")) + txt(" = ") + v("h") + txt(" ") + sqrt(txt("1 + 1/") + v("k")))
p("**Honest evaluation.** Choosing a model on the same data that measures it is optimistic; nested cross-validation, "
  "where inner folds choose and outer folds measure, removes this bias {cite:varma}. Every design choice in this project "
  "was made this way (Section 5.4).", align="justify")
h2("3.2  Existing solutions and research")
p("{tab:rel} compares existing solutions and the gap each leaves.", align="justify")
table(["Existing product / study", "What it does well", "Limitation that our product addresses"], [
    ["YASA open-source stager {cite:vallat}", "Free, human-level staging; confidence per epoch and night",
     "No range or trust label per nightly metric; no two-night comparison. Used inside our stager."],
    ["Consumer sleep trackers (seven devices) {cite:chinoy}", "Good sleep/wake detection at home",
     "One number per metric; inconsistent stages; accuracy known only for groups."],
    ["Validation framework (Menghini et al.) {cite:menghini}", "Standard Bland–Altman and epoch analysis with code",
     "Reports accuracy for a study group, after the fact; not next to the user's own number."],
    ["Wrist staging (Walch et al.) {cite:walch}", "Wake/NREM/REM from an Apple Watch",
     "About 72% accuracy and 59.6% of wake found; no uncertainty per night."],
    ["Dreem multi-scorer evaluation {cite:guillot}", "Five-scorer consensus as reference; human benchmark",
     "A benchmark for stagers, not a report for a researcher."],
], [3.0, 3.0, 4.2], caption="Existing solutions and the gap each leaves", key="rel", size=9.5)
h2("3.3  Gap addressed by this project")
box("Existing tools either stage a night or measure a stager's accuracy for a group. None puts next to each nightly number "
    "a range and a label whose meaning is stated in numbers, warns when a night is hard to score, refuses to interpret an "
    "individual two-night change that cannot be validated, and shows, by independent testing, where these statements do "
    "and do not hold. Sleep Report Card adds this trust layer on top of an existing stager.")

# =========================================================================================== 4 Concept selection
h1("4", "Concept Selection Summary")
h2("4.1  Concepts considered")
p("{tab:conc} summarises the four concepts considered.", align="justify")
table(["Concept", "Short description", "Main reason it was / was not selected"], [
    ["1", "Trust layer on the team's pilot-tested EEG + EOG stager", "Selected: highest score; only concept with "
                                                                     "validated ranges and labels"],
    ["2", "Trust layer on wrist-wearable data (Apple Watch)", "Not selected: the watch does not export raw signals; no "
                                                              "deep sleep; no paired nights for C5"],
    ["3", "Sleep diary with uncertainty", "Not selected: no dataset pairs diary entries with PSG; no stages"],
    ["4", "Trust layer on YASA", "Not selected as such, but built in: YASA became half of the v2/v3 stager after the "
                                 "Week 10 trial"],
], [0.9, 4.3, 5.0], caption="Concepts considered", key="conc", size=10)
h2("4.2  Decision matrix result")
p("{tab:dm} shows the weighted decision matrix. All criteria are user needs of the primary user and carry equal "
  "weight, because none was judged more important in advance; the sensitivity check below tests other weights. Each "
  "score follows a rule fixed before scoring (Assignment 2, Section 7). Input: 5 = the user already has it (PSG EDF), "
  "4 = no device but a daily task (diary), 2 = needs a raw export that is not available (watch). Metrics: 5 = all six, "
  "4 = five (no deep sleep from the wrist), 3 = four (no stages from a diary). Validated uncertainty: 5 = ranges and "
  "labels validated on the team's data, 3 = ranges only, or reference data available but not yet validated (YASA), 1 = "
  "no reference data. Feasibility: 5 = pilot runs end to end or the software is trivial, 4 = a separate pipeline or an "
  "untried integration. Safety and privacy: every concept can meet R8 and R11, so all score 4.", align="justify")
table(["Criterion (ref. R#)", "Weight %", "C1 own stager", "C2 wrist", "C3 diary", "C4 YASA"], [
    ["Input the primary user already has (R13)", "20", "5", "2", "4", "5"],
    ["Metrics supported (six)", "20", "5", "4", "3", "5"],
    ["Validated uncertainty per metric (R3, R4)", "20", "5", "3", "1", "3"],
    ["Feasibility in the schedule (R7)", "20", "5", "4", "5", "4"],
    ["Safety and privacy (R8, R11)", "20", "4", "4", "4", "4"],
    ["**Weighted total**", "100", "**4.80**", "3.40", "3.40", "4.20"],
], [4.0, 1.0, 1.4, 1.2, 1.2, 1.2], caption="Final decision matrix (scores 1–5, unchanged from Assignment 2)", key="dm",
    size=10)
p("A sensitivity check in Assignment 2 (uncertainty weighted 40%, input weighted 40%, safety removed) kept Concept 1 "
  "first and Concept 4 second.", size=10)
h2("4.3  Changes to the selected concept since Week 8")
box("**Stager:** the Week 10 trial kept the team model under the frozen rule, but the average of a night-normalised team "
    "model and YASA was best and became the stager (v2). **Correction:** removed (R2, {tab:chg}). **Analysis window:** "
    "the window model is trained on whole recordings (v3), after the leakage audit showed daytime wake being read as "
    "sleep. **Added:** hard-night warning, input quality gate, local site calibration. **Dropped:** wrist and EEG-only "
    "input, REST API. The trust-layer idea and the stager interface held up unchanged.")

# =========================================================================================== 5 Detailed design
h1("5", "Detailed Design")
h2("5.1  System architecture")
p("{fig:arch} shows the system architecture; {tab:blocks} lists its sub-systems, their inputs and outputs and the owning discipline.", align="justify")
R.figure(FIG / "fig1_architecture.png", "System block diagram. Solid arrows: the user's path from EDF file to the "
         "report on screen; dashed: offline inputs (validated half-widths and thresholds, frozen rules and wording). "
         "Colours show the owning discipline.", 17.0, key="arch")
table(["Sub-system / block", "Function", "Inputs → Outputs", "Owner"], [
    ["F1 Load and check", "Read EDF, check channels, rate, units, length, artefacts", "EDF file → signals, or "
                                                                                     "'No report' + reason", "SE (Erin)"],
    ["F2 Features", "30 s epochs; spectral and shape features with ±2 neighbouring epochs", "signals → feature matrix",
     "SE (Erin); BME channel check"],
    ["Window", "Lights-off to last predicted sleep + 30 min", "whole-night probabilities → start, end epoch",
     "SE (Erin)"],
    ["F3 Stager", "Mean of night-normalised LightGBM and YASA", "window signals → P(W, N1, N2, N3, REM)", "SE (Erin)"],
    ["F4 Metrics", "Six AASM metrics from probabilities", "probabilities → TST, SE, SOL, WASO, REM %, N3 %",
     "SE; BME definitions"],
    ["F6–F7 Trust", "90% range, label, hard-night flag, comparison gate", "metrics + frozen rules → labelled report",
     "SE; IE rules; BME wording"],
    ["F8 Page", "Displays the JSON report", "JSON → report card, hypnogram, comparison", "SE (Ömer)"],
    ["F9 Workbench", "Recomputes every result on public data", "datasets → results, half-widths, thresholds",
     "SE (Erin); IE analysis"],
], [2.0, 3.4, 3.3, 1.5], caption="Sub-systems and owners", key="blocks", size=9.5)
p("The design was not split by discipline after the concept stage; several decisions came from one discipline and "
  "changed the work of the others ({tab:decide}).", align="justify")
table(["Decision (discipline)", "What it changed in the product", "Effect on the other disciplines"], [
    ["AASM metric definitions (BME)", "Metric code F4 and the expert reference are computed with the same definitions "
                                      "(e.g. SOL to the first sleep epoch)", "SE implemented them; IE tests compare like "
                                                                            "with like"],
    ["Label rule: reliable only if the range is narrower than night-to-night variation (IE)", "SOL and WASO are shown "
     "as not eligible; REM % and N3 % as caution", "BME wrote one explanation per label; SE page shows text, icon and colour"],
    ["Label texts state both numbers, one decimal (BME, after C6)", "report.py texts and page layout changed", "SE "
     "re-tested the page; C8 checklist signed off"],
    ["Leakage audit of the pilot (SE)", "Window finder retrained (v3); all thresholds re-derived by nested CV",
     "IE re-froze the rules and rewrote the test plans before the independent tests"],
    ["Temazepam hypotheses H1–H7 (MBG)", "Two-night comparison tested on TST and SE (C5); group reference shown, no "
                                          "individual claim", "IE set the change thresholds for these two metrics"],
    ["Proportional SE bias, slope −0.39 (IE)", "SE range kept but flagged as level-dependent", "Future work: "
                                                                                              "level-dependent SE range (SE)"],
    ["JSON file as the only library–page contract (SE)", "Page never runs the model; versioned schema 0.1",
     "BME wording and IE rules change without touching the page code"],
], [3.0, 3.6, 3.6], caption="Design decisions that crossed discipline boundaries", key="decide", size=9.5)
h2("5.2  Hardware design  (not applicable)")
p("Not applicable: the product is software-only and reads EDF files recorded by existing PSG systems.")
h2("5.3  Embedded firmware design  (not applicable)")
p("Not applicable: no device or firmware is part of the product.")
h2("5.4  User application design")
h3("Platform and technology stack")
p("Python 3.12 on a desktop or laptop (Windows, macOS, Linux). Core libraries: NumPy and SciPy for signal features, "
  "LightGBM {cite:ke} for the stage model, YASA 0.8.1 {cite:vallat} as the second stager, Streamlit for the page. Python "
  "was chosen because the open sleep tools and the EDF ecosystem are in Python and the team already used it in the "
  "pilot; LightGBM because it trains in seconds on a laptop and its feature-based model needs no GPU. The library is a "
  "package (sleeprc) with a command-line entry point; versions are pinned to those that produced the validated results "
  "so a library upgrade cannot silently change a reported number. Ranges are written as a value with its range, a numeric format that conveys uncertainty with only a small loss of trust, smaller than for verbal statements {cite:vanderbles}.", align="justify")
h3("Software components")
p("{fig:comp} shows the package as a UML component diagram. The report builder depends on two interfaces only: a "
  "Recording (from the EDF reader) and a Stager with one method, predict_proba, which returns five stage probabilities "
  "per 30-s epoch. Any stager that provides this method can be plugged in; this is how the LightGBM-only, YASA-only and "
  "combined stagers were compared on the same code path. The command line writes a versioned JSON file and the page "
  "only reads it, so the page never runs the model and a report can be re-opened without the recording.", align="justify")
R.figure(FIG / "fig_components.png", "UML component diagram of the sleeprc package and the page. Ball and socket: "
         "provided and required interfaces; dashed arrows: dependencies; dashed boxes: files (artifacts).", key="comp")
h3("Stager and analysis window")
p("The stager averages two probability estimates per epoch: a LightGBM model on 120 spectral features of one EEG and one "
  "EOG channel, with the same features also robust-scaled within the night (median and IQR; removing device and person amplitude "
  "differences), and the pre-trained YASA model {cite:vallat}. The analysis window starts at lights-off and ends 30 min "
  "after the last epoch predicted as sleep. In v3 the model that finds this end is trained on whole recordings, "
  "including daytime wake; this cut the distance between the window end and the expert's from 97 to 47 min on "
  "Sleep-EDF (Section 6.3). {tab:model} gives the settings needed to rebuild the models.", align="justify")
table(["Part", "Specification (enough to rebuild the models from the repository)"], [
    ["Epoch features (per channel)", "12 per 30-s epoch: log total power 0.5–30 Hz (Welch, 4-s segments); relative "
                                     "power in 0.5–2, 2–4, 4–8, 8–11, 11–16 and 16–30 Hz; SD, skewness, kurtosis, "
                                     "zero-crossing rate, peak-to-peak amplitude"],
    ["Context", "Features of the 2 previous and 2 next epochs appended: 60 per channel, 120 for EEG + EOG"],
    ["Night normalisation", "The 120 features also robust-scaled within the analysis window (minus the median, divided by the IQR): 240 inputs"],
    ["Stage model", "LightGBM multiclass (W, N1, N2, N3, REM): 200 trees, learning rate 0.05, 31 leaves, ≥ 20 epochs per "
                    "leaf, 80% row and 50% feature subsampling, seed 0, deterministic; trained on the 153 Sleep-EDF "
                    "nights (models/lgbm_eeg_eog_norm_v2.txt)"],
    ["Window finder", "Same 120 features and settings, trained on every scored epoch of the 153 whole Sleep-EDF "
                      "recordings, daytime wake included (models/lgbm_eeg_eog_window_v3.txt)"],
    ["Second stager", "YASA 0.8.1 pre-trained model on the same EEG and EOG (age and sex optional); equal-weight average "
                      "with the stage model"],
    ["Input requirements", "Sampling rate ≥ 80 Hz (YASA), at least 3 h after lights-off, readable EDF header"],
], [2.6, 7.6], caption="Stager features and model settings (sleeprc/features.py, src/v2_candidates.py, "
                       "scripts/freeze_v3.py)", key="model", size=9.5)
h3("Input quality gate")
p("Before staging, every night passes the input checks in {tab:gate}. A night that fails any of them gets no numbers, "
  "only the reason ({fig:withheld}). The thresholds were set on Sleep-EDF so that no development night is rejected "
  "(scripts/calibrate_quality.py); they are input checks, not part of the frozen measurement rules. Ten of ten "
  "prepared malformed files were rejected (T9).", align="justify")
table(["Check (per channel, on the analysis window)", "Threshold", "Rejected when"], [
    ["Sampling rate", "≥ 60 Hz (gate); ≥ 80 Hz for the default stager (YASA)", "Below either limit"],
    ["Analysis window length", "≥ 3 h", "Shorter window"],
    ["Typical amplitude (median epoch SD)", "2–300 µV", "Outside the range (wrong units or channel)"],
    ["Flat epoch", "Epoch SD < 0.5 µV", "Counts as a bad epoch"],
    ["Extreme epoch", "Epoch SD > 10 × the channel's median epoch SD", "Counts as a bad epoch"],
    ["Non-finite samples", "Any NaN or infinite value in the epoch", "Counts as a bad epoch"],
    ["Bad epochs, all channels together", "≤ 20% of the window", "More than 20% bad"],
], [3.6, 3.6, 3.0], caption="Input quality gate (sleeprc/quality.py)", key="gate", size=9.5)
h3("Metrics, ranges and labels")
p("{tab:metrics} defines the six metrics, and {tab:rules} gives the frozen v3 numbers behind their ranges and labels.", align="justify")
table(["Metric", "Definition (window = lights-off to window end)", "Unit"], [
    ["TST", "Expected sleep time, Equation 1", "min"], ["SE", "TST divided by window length, Equation 2", "%"],
    ["SOL", "Lights-off to first sleep epoch", "min"], ["WASO", "Wake between first and last sleep epoch", "min"],
    ["REM %, N3 %", "Share of TST in the stage, Equation 3", "%"],
], [1.6, 6.8, 1.0], caption="Nightly metrics (AASM definitions, BME sheet)", key="metrics", size=10)
table(["Metric", "90% half-width h", "Within-person SD", "Mean", "Label"], [
    ["TST", "±40.6 min", "53.4 min", "415.9 min", "Reliable"], ["SE", "±8.3 points", "9.9 points", "77.4 points",
                                                                "Reliable"],
    ["REM %", "±8.1 points", "6.0 points", "20.1 points", "Interpret with caution"],
    ["N3 %", "±11.0 points", "4.8 points", "10.2 points", "Interpret with caution"],
    ["SOL", "±24.0 min", "22.4 min", "17.7 min", "Not eligible"], ["WASO", "±37.4 min", "93.9 min", "93.2 min",
                                                                   "Not eligible"],
], [1.4, 2.0, 2.0, 1.8, 2.8], caption="Frozen rules v3 (tag rules-v3-2026-12-09); hard-night threshold 0.6051, "
                                     "two-night thresholds TST 102.8 min and SE 14.2 points", key="rules", size=10)
p("The labels are derived from the development data; T3 (Section 7.2) shows where they hold on independent data. "
  "Each label states both numbers on screen, for example: 'reliable: error range ±40.6 min is smaller than typical "
  "night-to-night change ±53.4 min'. Individual two-night changes are not validated for any metric (Section 7.2, T4), so "
  "the comparison shows 'Individual change interpretation has not been validated for this metric', the group reference "
  "from the 22-person drug study (TST +22.0 min, 95% CI +6.3 to +37.6; rules v3.1, Section 7.3) and 'This is a group average, not this "
  "participant's change.'", align="justify")
h3("Main screens and user workflow")
p("The user runs one command (Appendix A), then opens the JSON report in the page. {fig:ui} shows a night: intended-use "
  "statement, hard-night warning, then for each metric its value, 90% range and label with icon and explanation, and "
  "the estimated hypnogram. A night that fails the quality gate shows only the reason ({fig:withheld}).", align="justify")
R.figure(IMG / "ui_report_card.png", "Report card of one night in the Streamlit page (drug-study participant 8, placebo "
         "night, rules v3; a v3.1 report differs only in the version line): intended use, hard-night warning, value, 90% range and label (text, icon and colour) per "
         "metric, and the estimated hypnogram.", 15.5, key="ui")
R.figure(IMG / "ui_withheld.png", "The same recording with a lights-off time that leaves less than 3 hours: the quality "
         "gate withholds the report and the page shows only the reason.", 15.5, key="withheld")
h3("Security and privacy")
p("All processing runs on the user's computer; there are no accounts, no server and no cloud. The page keeps an uploaded "
  "report in memory only, the command line writes only the report the user asks for, and Streamlit's usage statistics "
  "are switched off. A test with the network blocked confirmed 0 connections (T10).", align="justify")
h2("5.5  Interfaces and communication")
p("The blocks communicate through files and in-process calls; no network protocol is used. The library's stager "
  "interface returns an array of shape (epochs × 5); the trust layer returns a versioned JSON report, which is the only "
  "contract between library and page ({tab:json}).", align="justify")
table(["Interface", "Format", "Content and error handling"], [
    ["Input", "EDF (16-bit, any record length); one EEG + one EOG channel, or a derivation 'A-B'",
     "Unreadable header, missing channel or rate below 80 Hz → one line 'No report: <reason>', exit code 2"],
    ["Stager interface", "predict_proba(recording) → n × 5 array", "Any stager meeting it can be swapped in (YASA was)"],
    ["Report", "JSON, schema 0.1, UTF-8", "rules_version, window, quality, night_difficulty, metrics (value, range90, "
                                          "half_width, label, label_text), hypnogram; metrics null if withheld"],
    ["Comparison", "JSON with night_a, night_b, change", "per metric: validated flag, text, cohort reference"],
    ["Site calibration", "CSV (night, metric, estimate, expert) → JSON (k, offset)", "Report records the offsets; "
                                                                                     "warning below 15 nights"],
    ["Page", "Reading layer (app/reading.py)", "Unknown schema → visible warning; non-UTF-8 file read and noted"],
], [2.0, 3.6, 4.6], caption="Interfaces and data formats", key="json", size=9.5)
p("{tab:example} shows part of a real report, the placebo night of drug-study participant 8 "
  "(examples/subject8_placebo_vs_temazepam.json, the night in {fig:ui}).")
table(["JSON field", "Value in the example"], [
    ["schema_version / rules_version", "0.1 / rules-v3.1-2026-12-13"],
    ["window", "start_epoch 0, end_epoch 951, minutes 475.5, lights_off_given true"],
    ["quality", "passed true, reasons [], bad_epoch_fraction 0.023"],
    ["night_difficulty", "mean_entropy 0.6111, threshold 0.6051, hard_night true, text 'Hard night: …'"],
    ["metrics.TST", "value 349.7, unit min, range90 [309.1, 390.3], half_width 40.6, within_person_sd 53.4, "
                    "label reliable"],
    ["metrics.TST.label_text", "'reliable: error range ±40.6 min is smaller than typical night-to-night change ±53.4 min'"],
    ["change.TST (comparison file)", "validated false; cohort_reference mean 22.0, ci95 [6.3, 37.6]; text 'Individual "
                                     "change interpretation has not been validated for this metric.'"],
    ["hypnogram", "951 integers, 0 = W, 1 = N1, 2 = N2, 3 = N3, 4 = REM"],
], [3.0, 7.2], caption="Example report (excerpt)", key="example", size=9.5)

# =========================================================================================== 6 Implementation
h1("6", "Implementation and Integration", page_break=False)
h2("6.1  Build process and tools")
p("{tab:tools} lists the build sequence and the tools used.", align="justify")
table(["Week / dates", "What was built", "Tools"], [
    ["Week 9 (to 2 Dec)", "Pilot on Sleep-EDF and wrist data; rules frozen (rules-2026-12-02)", "Python, LightGBM, Git"],
    ["Week 10 (3–8 Dec)", "Library sleeprc behind the stager interface; YASA trial; v2 stager; quality gate; UCDDB and "
                          "DOD-H runs; v2.1 (correction off)", "Python, YASA, h5py"],
    ["8–9 Dec", "Leakage audit; nested selection of window and stager; v3 frozen; DOD-O and HMC test plans, blind runs and "
                "scoring", "Python, scikit-learn"],
    ["10–12 Dec", "Packaging and tests (Ömer); Streamlit page; label wording, C6 session, C8 checklist (Meva); "
                  "proportional-bias analysis (Esma); hypotheses (Atakan); R9–R11 tests and fixes; calibration command",
     "Streamlit, pytest, PyMuPDF"],
], [2.0, 5.8, 2.4], caption="Build sequence and tools", key="tools", size=9.5)
p("Each block was tested on its own before integration: the library against the pilot's numbers (difference 0.000 on "
  "held-out nights), the page against every example report, and the full pipeline end to end on 206 external nights. "
  "Version control used Git with tags for every freeze, plan approval, blind run and scoring.", align="justify")
h2("6.2  Prototype")
p("The prototype is the installed package and page shown in {fig:ui} and {fig:withheld}; the repository's example "
  "report (examples/subject8_placebo_vs_temazepam.json) can be opened in the page without any data.", align="justify")
h2("6.3  Problems encountered and solutions")
p("{tab:prob} lists the main problems met during the build and how each was solved.", align="justify")
table(["Problem", "Root cause (how found)", "Solution implemented", "Effect on requirements"], [
    ["Pilot results looked better than the product would achieve", "Leakage audit: on Sleep-EDF the window ended at the "
     "expert's last sleep epoch, which the product cannot know", "Every evaluation uses the product's own window; "
     "honest TST error SD 48.5 min instead of 30.4", "R1, R3, R4 re-measured"],
    ["Window ran > 3 h past the night on 38 of 153 nights", "Window model trained only inside windows; read daytime "
     "wake as sleep (per-night analysis)", "Window model trained on whole recordings, chosen by nested CV in 9 of 10 "
     "folds: 38 → 17 nights", "R1, R3 improved"],
    ["Correction created +14 to +20 min bias in new hospitals", "Learned Sleep-EDF scoring habits (comparison with and "
     "without correction)", "Correction switched off (v2.1, v3)", "R2 removed"],
    ["DOD-O first run: stage agreement 0.41", "Signal files start at the first jointly scored epoch; lights-off applied "
     "twice (lag analysis, file's own hypnogram)", "Alignment fixed; run 1 kept as invalid; plan addendum; rerun once",
     "R1, R3, R4 valid"],
    ["Model files would not load on Windows", "Git converted line endings; LightGBM stores tree sizes in bytes",
     ".gitattributes keeps model files unchanged; regression test", "R13 (portability)"],
    ["6 of 10 malformed files produced a traceback", "No error handling; YASA needs 80 Hz but the gate allowed 60 Hz "
     "(R10 test)", "Clear EDF error messages; rate checked before staging; 'No report: <reason>'", "R10: 4 → 10 of 10"],
    ["Grey caption text below contrast target; no icons", "R9 inspection: caption 3.1:1", "Icons on labels; key "
     "statements in body text (6.4:1)", "R9 met for labels and warnings"],
    ["Download of DOD stalled at 0 bytes", "Zenodo rate limit on 8 parallel requests", "2 parallel requests, resumable "
     "download", "Schedule only"],
], [2.4, 2.8, 2.9, 1.6], caption="Problems encountered and solutions", key="prob", size=9)

# =========================================================================================== 7 Testing
h1("7", "Testing and Verification", page_break=False)
h2("7.1  Test set-up and equipment")
p("{tab:setup} describes the test set-up.", align="justify")
table(["Item", "Details"], [
    ["Computer", "Team Windows 11 PC, 32 GB RAM; for C7 also an 8 GB laptop (Windows 11); Python 3.12; library versions pinned in requirements.txt"],
    ["Development data", "Sleep-EDF Expanded: 153 healthy nights of 78 people and 44 drug-study nights of 22 people "
                         "{cite:sleepedf, kemp2000}; UCDDB, 25 apnoea nights {cite:ucddb}; DOD-H, 25 nights scored by 5 "
                         "experts {cite:guillot}. All from PhysioNet {cite:goldberger, pollard} or Zenodo, checksum-verified."],
    ["Independent tests", "DOD-O, 55 apnoea patients, 5 experts {cite:guillot}; HMC, 151 patients from a hospital and "
                          "device never used before, AASM 2.4 {cite:hmc, hmcdata}"],
    ["Protocol", "Nested person-wise CV for every choice; rules frozen and tagged; test plan approved before download; "
                 "blind run (no expert labels read) committed before a single scoring run"],
    ["Software tests", "pytest (25 tests); prepared malformed files (R10); network-blocked run (R11); screenshot "
                       "contrast measurement (R9)"],
    ["Data recording", "Every result written by a script to results/ and committed (Appendix D)"],
], [2.2, 8.0], caption="Test set-up", key="setup", size=9.5)
h2("7.2  Test plan and results")
table(["Test", "Req.", "Procedure (short)", "Target", "Measured result", "Trials", "P / F"], [
    ["T1", "R1", "Bland–Altman, frozen v3, independent tests", "|bias| ≤ 10 min / 2 pts; SD < 53.4 / 9.9",
     "DOD-O TST +17.5 (SD 32.4), SE +3.6 (6.9); HMC TST −18.9 (37.3), SE −4.1 (7.9). Development: all within bias",
     "55 + 151", "Fail"],
    ["T2", "R3", "Coverage of the 90% range", "80–95%", "DOD-O TST/SE 78/78% [66, 87], REM 89%, N3 95%; HMC TST 81% [75, 87], "
                                                        "SE 75% [68, 82], REM 90%, N3 64% ({tab:cover})", "55 + 151", "Partly"],
    ["T3", "R4", "Nights within the within-person SD, reliable metrics", "≥ 85%", "DOD-O TST 84%, SE 82%; HMC TST 87%, "
                                                                               "SE 82%", "55 + 151", "Partly"],
    ["T4", "R5", "Drug study: change bias; caught / false", "(a) ≤ 10 min, 2 pts; (b) ≥ 5 events",
     "(a) TST +7.4 min (pass), SE +2.1 pts (misses ≤ 2 by 0.1); r = 0.91 / 0.90; (b) 3 and 1 meaningful changes, so "
     "not validated; display off", "22 pairs",
     "Partly"],
    ["T5", "R6", "Usability session, 3 questions, no hints", "≥ 8 / 10 in ≤ 180 s", "8 / 10 (median 177.5 s)", "10",
     "Pass"],
    ["T6", "R7", "Timed: CLI file → JSON, page render", "≤ 60 s", "8 GB laptop: 15.4 s typical, worst 26.5 s "
                                                                   "(10/10 nights); 32 GB PC ≈ 14 s", "10 + 5; 206", "Pass"],
    ["T7", "R8", "Every report text vs C8 checklist", "0 claims", "0 found after 3 wording fixes; checklist signed "
                                                                  "off by the BME lead and team (13 Dec)", "9 items", "Pass"],
    ["T8", "R9", "Contrast from screenshot; icons", "≥ 4.5:1; 100%", "Labels and warnings 5.4–8.5:1; icons on 100% "
                                                                       "of labels; grey file-details caption 3.1:1 "
                                                                       "(below target)", "6 colours",
     "Partly"],
    ["T9", "R10", "10 malformed EDF files + 1 valid", "100% rejected", "10 / 10 rejected with one line; valid file "
                                                                       "reported", "11", "Pass"],
    ["T10", "R11", "Run with network blocked, writes logged", "0 sent, 0 kept", "0 connections; no file except the "
                                                                                "requested report", "1", "Pass"],
    ["T11", "R12", "Inspection of the page", "0 scores", "No composite score or time-in-bed target", "1", "Pass"],
    ["T12", "R13", "Process EDF files from several sources", "100%, ≥ 2 sources", "Sleep-EDF 197, UCDDB 25, HMC 151 "
                                                                                 "processed; channel layouts differ; other vendors not tested",
     "373", "Pass"],
], [0.6, 0.6, 2.2, 1.6, 3.4, 0.9, 0.7], caption="Test plan and results (source: results/ files, Appendix D)",
    key="tests", size=9)
p("T1–T3 report the frozen v3 product on data never used to build it. On the development data (out-of-fold Sleep-EDF; "
  "UCDDB and DOD-H already seen) TST and SE passed C1 everywhere (bias −4.1 to +0.7 min), so the failures are a "
  "transfer effect, not a design that never worked. C1 and C4 can seem to disagree: on DOD-O the TST error SD "
  "(32.4 min) is well below the within-person SD (53.4 min), yet only 84% of nights fall within ±53.4 min. The cause "
  "is the +17.5 min bias, which shifts the error distribution: with this bias and SD a normal distribution puts 85% of "
  "nights inside, without the bias 90%. The C4 shortfall comes from the offset, not from the spread.", size=10)
p("**What 'reliable' means after the independent tests.** The labels were frozen on the development data and were not "
  "changed after scoring, so that the independent tests remain a fair check. On those tests the reliable label met C4 "
  "(≥ 85% of nights within the night-to-night SD) only for TST in HMC (87%); TST in DOD-O (84%) and SE in both tests "
  "(82%) fell short. A reliable label is therefore supported for populations like the development data; in a new "
  "laboratory it should be read together with local calibration (Section 7.3), and re-deriving the labels there is "
  "listed as future work (Section 11.3).", align="justify")
h2("7.3  Results and discussion")
p("**Same spread, different offset.** {fig:bias} shows the total-sleep-time bias of the same frozen tool in five "
  "populations. Within the development data the bias stays inside ±10 min; in the two independent tests it is "
  "outside, and with opposite signs. {fig:ba} shows that the scatter is moderate: the error SD (32.4 and 37.3 min) is "
  "below the within-person SD (53.4 min) and on DOD-O equal to the spread between one expert and the other four "
  "(33.0 min). The failure is therefore mainly a constant shift, which a researcher would not see from an accuracy "
  "figure. The bias has two parts: a constant offset per population, discussed here, and a smaller part that depends "
  "on the value (proportional bias, below). Local calibration with a mean offset corrects only the first.",
  align="justify")
R.figure(FIG / "fig_bias_by_dataset.png", "Total-sleep-time bias of v3 in five datasets: tool − expert, mean with 95% CI, "
         "in three development and two independent datasets; green band: C1 target ±10 min.", 15.0, key="bias")
R.figure(FIG / "fig_bland_altman_tst.png", "Bland–Altman plots of total sleep time on the two independent tests: bias "
         "(orange) and 95% limits of agreement (dashed).", 17.0, key="ba")
table(["Metric", "DOD-O bias / SD", "DOD-O coverage", "HMC bias / SD", "HMC coverage", "Expert spread (DOD-O)"], [
    ["TST (min)", "+17.5 / 32.4", "78%", "−18.9 / 37.3", "81%", "33.0"],
    ["SE (points)", "+3.6 / 6.9", "78%", "−4.1 / 7.9", "75%", "7.2"],
    ["SOL (min)", "−3.8 / 10.8", "96%", "+3.1 / 10.2", "94%", "15.3"],
    ["WASO (min)", "−8.5 / 29.8", "78%", "+18.6 / 32.0", "83%", "26.0"],
    ["REM (points)", "+2.6 / 4.2", "89%", "+2.8 / 4.0", "90%", "3.9"],
    ["N3 (points)", "−2.1 / 4.7", "95%", "−10.1 / 7.1", "64%", "12.0"],
], [1.7, 1.8, 1.4, 1.8, 1.4, 1.9], caption="Independent tests per metric (coverage target 80–95%); expert spread = SD "
                                           "of one expert against the other four", key="indep", size=9.5)
p("**Coverage of the ranges (R3).** Each frozen half-width is a conformal quantile of out-of-fold errors with equal "
  "weight on the three development datasets. Nested inside each development dataset, coverage is 90–92%, inside the "
  "85–95% target ({tab:cover}). The product uses one width per metric for all datasets; with it, Sleep-EDF TST falls "
  "to 81%, because its own nested width (±58.9 min) is wider than the frozen ±40.6 min. On the independent tests, TST "
  "and SE coverage is 75–81%, at or below the 80% external limit; all four 95% confidence intervals include 80%, so the "
  "shortfall is likely but not certain. Sleep-EDF has two nights per person, so its coverage intervals are computed "
  "by resampling people rather than nights; they are one to two points wider than if nights were independent.", align="justify")
table(["Dataset", "Role", "Nights", "TST nested", "TST frozen v3", "SE nested", "SE frozen v3"], [
    ["Sleep-EDF", "Development", "153", "90%", "81% [74, 88]*", "90%", "87% [81, 92]*"],
    ["UCDDB", "Development", "25", "92%", "92% [75, 98]", "92%", "88% [70, 96]"],
    ["DOD-H", "Development", "25", "92%", "100% [87, 100]", "92%", "100% [87, 100]"],
    ["DOD-O", "Independent", "55", "—", "78% [66, 87]", "—", "78% [66, 87]"],
    ["HMC", "Independent", "151", "—", "81% [75, 87]", "—", "75% [68, 82]"],
], [1.5, 1.6, 1.0, 1.3, 1.7, 1.3, 1.7], caption="Coverage of the 90% range: nested = each development dataset's own "
                                                 "leave-one-person-out width; frozen v3 = the product's single width "
                                                 "(TST ±40.6 min, SE ±8.3 points), Wilson 95% CI; * person-level bootstrap CI (78 people, "
                                                 "two nights each)", key="cover", size=9.5)
p("**Where the error comes from.** Epoch-level analysis explains both offsets. In DOD-O, 93% of the falsely detected "
  "sleep lies in wake after sleep onset, and in 30% of those epochs all five experts agreed on wake: brief arousals and "
  "quiet wake of apnoea patients look like light sleep with EEG and EOG only. In HMC the opposite happens: 38% of the "
  "technicians' N1 epochs are read as wake, and half of N3 as N2 ({fig:conf}). Stage agreement reached 0.839 on DOD-O "
  "(single expert 0.806) and 0.738 on HMC.", align="justify")
R.figure(FIG / "fig_confusion_hmc.png", "Epoch confusion matrix on HMC (row %, rows = technicians): N1 is often read as "
         "wake and N3 as N2.", 9.0, key="conf")
p("**Hard-night warning.** On DOD-O, flagged nights had a TST error of 42.8 min against 16.3 min (p = 0.004), and the "
  "five experts disagreed more on them (TST SD between experts 27.5 against 10.0 min, p < 0.001). On HMC the warning "
  "still separated errors (37.6 against 16.4 min) but flagged 60% of nights, so its Sleep-EDF threshold is too low for "
  "that population.", align="justify")
p("**Local calibration.** Because the failure is an offset, the frozen site-calibration procedure (mean offset of k "
  "locally scored nights, range widened by Equation 7) was tested as a planned secondary analysis. {fig:calk} shows that "
  "5 nights are not enough, while with 15 nights HMC passes C1, C3 and C4 for TST in 67%, 96% and 98% of 1000 random "
  "draws, and all three together in 67% (SE 52%; results/hmc/calibration_joint.txt). SE remains weaker (C4 in 63% of draws). Fifteen nights is therefore an experimental recommendation, not a "
  "guarantee: even with 15 nights TST misses C1 in a third of draws, and the recommendation has not been confirmed at a "
  "real laboratory. Each draw splits HMC by person (k people calibrate, the others are scored), so it is a split-sample "
  "check inside one hospital, not a prospective validation. Equation 7 also assumes that the error has the same "
  "variance at every level; SE errors grow at low values (proportional bias, below) and have heavy tails, which is "
  "consistent with the weaker SE result.", align="justify")
R.figure(FIG / "fig_calibration_k.png", "Site calibration and the number of locally scored nights: share of random draws in which TST passes C1 "
         "and C4 (DOD-O exploratory curve; HMC planned before scoring).", 14.0, key="calk")
p("**Does the error depend on the value?** The IE proportional-bias analysis regresses each night's error on the mean "
  "of tool and expert {cite:bland99}. A negative slope means that low values are overestimated and high values "
  "underestimated. SE shows this trend in all five datasets (DOD-H borderline), TST in UCDDB (−0.28), DOD-O "
  "(−0.17) and HMC (−0.15) but not in Sleep-EDF or DOD-H ({tab:prop}, {fig:prop}). In DOD-O the SE range therefore "
  "covers only 57% of the lower-half nights against 100% of the upper half. One fixed width per metric is too narrow "
  "for short or fragmented nights; a level-dependent range has to be built and tested on new data (Section 11.3), not "
  "re-fitted on these test sets.", align="justify")
table(["Dataset", "Nights", "TST slope [95% CI]", "SE slope [95% CI]"], [
    ["Sleep-EDF (clustered by person)", "153", "+0.06 [−0.07, +0.19]", "−0.20 [−0.28, −0.12]"],
    ["UCDDB", "25", "−0.28 [−0.44, −0.13]", "−0.34 [−0.55, −0.13]"],
    ["DOD-H", "25", "−0.05 [−0.12, +0.03]", "−0.14 [−0.28, −0.001]"],
    ["DOD-O", "55", "−0.17 [−0.28, −0.06]", "−0.39 [−0.52, −0.25]"],
    ["HMC", "151", "−0.15 [−0.23, −0.08]", "−0.27 [−0.36, −0.17]"],
], [3.6, 1.2, 2.7, 2.7], caption="Proportional bias of v3: slope of the error on the mean of tool and expert "
                                 "(results/proportional_bias_v3.txt)", key="prop", size=9.5)
R.figure(FIG / "fig_proportional_dodo.png", "Proportional bias in DOD-O: error against the mean of tool and expert, with "
         "the fitted line and the frozen 90% range (dashed); orange points fall outside the range.", 16.0, key="prop")
p("**Changes within a person (T4).** Across the 22 drug-study pairs, the tool's temazepam-minus-placebo change followed "
  "the experts' change closely (r = 0.91 for TST, 0.90 for SE). The group mean change was larger than the experts' "
  "(TST +22.0 against +14.6 min, SE +4.5 against +2.4 points): the TST difference of +7.4 min meets the ≤ 10 min "
  "target, the SE difference of +2.1 points misses the ≤ 2 point target by 0.1. Rules v3 "
  "had carried over the group reference of v2 (TST +22.8 min, 95% CI +6.3 to +39.3; SE +4.9 points) without "
  "re-deriving it. Rules v3.1 (13 December) replaces it with the v3 values, +22.0 (+6.3 to +37.6) and +4.5 (+1.7 to "
  "+7.4) (results/v3_telemetry.txt). Nothing else changed: an automated test checks that every number used by the "
  "tests is identical to v3, so the results of v3 apply to v3.1, the product default.", align="justify")
p("**Sources of error and uncertainty.** The reference is itself uncertain: one technician per night in Sleep-EDF and "
  "HMC, and experts disagree on about 17% of epochs {cite:rosenberg}. Sleep-EDF has two nights per person, which makes "
  "its conformal quantile less precise than 153 nights suggest; its coverage intervals are person-clustered ({tab:cover}). The first DOD-O run was invalid because of an alignment bug in the "
  "evaluation code (Section 6.3); it is kept in the repository and reported, and v3 did not change between the runs. "
  "The proportional bias described above adds a further error source for low values.", align="justify")
h2("7.4  User or stakeholder evaluation")
table(["Item", "Details"], [
    ["Participants", "10 university classmates as uninstructed proxy users for sleep researchers; no Group 1 members "
                     "and nobody from the earlier wording check"],
    ["Approval and ethics", "Instructor consulted by e-mail before recruiting; no formal approval required. No personal "
                            "or health data; sheets numbered P01–P10 (KVKK)"],
    ["Task", "Static screens of drug-study participant 8 (single night with hard-night warning; two-night comparison), "
             "three questions, at most 180 s, no hints"],
    ["Results", "Q1 trust TST and SE: 10/10; Q2 caution for REM and N3 on a hard night: 9/10; Q3 group reference is not "
                "this person's change: 8/10; overall 8/10 (target ≥ 8/10), median 177.5 s"],
    ["Observations", "Both failures were on Q3 ('22-person pilot group reference' was hard to understand). Participants were told they had at most 3 minutes; most took their time instead of "
                     "answering quickly, and half used the full 180 s, so the median time reflects the time allowed "
                     "rather than the time needed. The sentence 'This is a group average, not this participant's "
                     "change' was added afterwards; it passed the C8 wording check but was not re-tested with users."],
    ["Limitations", "Students, not sleep researchers; 8/10 is at the limit of the target, so C6 passes narrowly and is "
                    "a formative finding: the Q3 sentence added afterwards has not been re-tested with users. "
                    "The screens showed the earlier group reference (+22.8 min), replaced in rules v3.1 by +22.0 min (Section 7.3). "
                    "Speed was not asked for, so the time limit was met but reading speed was not measured; the median of "
                    "177.5 s is an upper bound for reading time"],
], [2.2, 8.0], caption="Usability evaluation (C6)", key="usab", size=9.5)
h2("7.5  Traceability: from need to proof")
p("{tab:trace} traces each success criterion from requirement to test and evidence.", align="justify")
table(["Success criterion (A1)", "Requirement(s) (A2)", "Test(s)", "Met?", "Evidence"], [
    ["C1 TST and SE agreement", "R1", "T1", "Partly", "Development pass; both independent tests fail on bias "
                                                       "({tab:indep}, {fig:bias}, {fig:ba})"],
    ["C2 Correction removes bias", "R2", "—", "Removed", "Correction harmful externally ({tab:chg})"],
    ["C3 90% range coverage", "R3", "T2", "Partly", "REM, SOL, N3 (DOD-O) pass; TST/SE 75–81% ({tab:indep})"],
    ["C4 Reliable label holds", "R4", "T3", "Partly", "HMC TST 87% pass; SE 82% and DOD-O fail ({tab:tests})"],
    ["C5 Two-night change", "R5", "T4", "Partly", "(a) TST pass, SE misses by 0.1 pt; (b) too few events, display off ({tab:tests})"],
    ["C6 Report understood", "R6, R9", "T5, T8", "Yes", "8/10 ({tab:usab}); labels 5.4–8.5:1 with icons; one grey caption 3.1:1 (R9 partly)"],
    ["C7 Speed", "R7, R10, R13", "T6, T9, T12", "Yes", "≈ 15 s on 8 GB; 10/10 bad files rejected ({tab:tests})"],
    ["C8 No medical claim", "R8, R11, R12", "T7, T10, T11", "Yes", "0 claims; checklist signed off (13 Dec); 0 files sent"],
], [2.6, 1.6, 1.3, 1.1, 3.6], caption="Traceability from success criteria to evidence", key="trace", size=9.5)

# =========================================================================================== 8 Safety
h1("8", "Safety, Ethics and Sustainability", page_break=False)
p("{tab:haz} updates the hazard analysis with what was built and tested; {tab:safety} summarises safety, privacy, ethics and sustainability.", align="justify")
table(["Hazard", "Cause", "Severity", "Control implemented in the final product", "Verified by"], [
    ["A wrong number is trusted and the user worries or changes habits", "Model error, other population", "M",
     "90% range and label on every metric; caution / not eligible labels; hard-night warning; site calibration", "T1–T3"],
    ["A measurement error is read as a real change", "Two-night noise", "M", "Individual change display off; labelled "
     "group reference with 'not this participant's change'", "T4, T5"],
    ["The report is read as a diagnosis", "Wording", "H", "No disease names, thresholds or prompts; intended-use line "
     "on screen", "T7"],
    ["A malformed file gives plausible numbers", "Wrong channel, units, rate, corrupt file", "M", "Quality gate and "
     "input checks; 'No report: <reason>'", "T9"],
    ["Health data leak", "Upload or storage", "M", "Local processing only; nothing kept; usage statistics off", "T10"],
], [2.6, 1.8, 0.8, 3.6, 1.2], caption="Hazard analysis, updated with what was built and tested", key="haz", size=9.5)
p("**Residual risk.** The main risk that remains is a 'reliable' label that does not hold in a new population: on the "
  "independent tests the SE label met C4 in 82% of nights on both datasets (target 85%) and TST in 84% (DOD-O) and 87% "
  "(HMC). The controls (the intended-use line, the validation population stated in Appendix A, the hard-night warning "
  "and the advice to calibrate locally) reduce this risk but do not remove it, so a reliable label means 'reliable on "
  "data like the development data', not 'verified for this laboratory'. A second residual risk is privacy after "
  "export: the JSON report holds no name, birth date or other identifier, but its file path and recording start "
  "time can identify a recording when combined with a laboratory log; Appendix A therefore tells users to remove the "
  "file path before sharing.", align="justify")
table(["Area", "Final product"], [
    ["Electrical / user safety", "Not applicable: software only, runs on the user's own computer; no electrical part."],
    ["Data privacy and security", "No personal data collected by the team; demonstrations use public, de-identified "
                                  "recordings; user files processed in memory, only the requested JSON is written; "
                                  "the JSON still contains the file path and recording start, which the user should "
                                  "remove before sharing."],
    ["Ethical considerations", "Usability test with consenting adult volunteers, no personal data, instructor "
                               "consulted; non-diagnostic claims only; limitations stated (validation population, "
                               "site offset); the invalid DOD-O run and all failures reported."],
    ["Sustainability", "No hardware or e-waste; runs on existing laptops in about 15 s per night; no cloud servers; "
                       "open-source code reusable by other labs."],
], [2.6, 7.6], caption="Safety, privacy, ethics and sustainability", key="safety", size=9.5)

# =========================================================================================== 9 Cost
h1("9", "Cost Analysis", page_break=False)
p("{tab:cost} is the final bill of materials.", align="justify")
table(["#", "Item", "Qty", "Unit price", "Total", "Supplier / date"], [
    ["1", "Team laptops / PC (already owned)", "5", "0 TL", "0 TL", "Team members, Dec 2026"],
    ["2", "Python 3.12, NumPy, SciPy, scikit-learn, LightGBM, YASA, Streamlit (open source)", "1 set", "0 TL", "0 TL",
     "PyPI, Dec 2026"],
    ["3", "Datasets: Sleep-EDF, UCDDB, DOD-H, DOD-O, HMC (open licences)", "5", "0 TL", "0 TL", "PhysioNet, Zenodo, "
                                                                                              "Dec 2026"],
    ["4", "Public code repository", "1", "0 TL", "0 TL", "GitHub Free"],
    ["5", "Development effort (not charged; shadow cost in {tab:labour})", "≈ 200 h", "—", "0 TL", "Student project"],
    ["", "**Final total**", "", "", "**0 TL**", ""],
    ["", "Assignment 2 estimate", "", "", "0 TL", "Unchanged"],
], [0.4, 4.6, 0.9, 1.1, 1.1, 2.1], caption="Final bill of materials", key="cost", size=9.5)
p("The cash cost of the prototype is zero. To show what the product would cost outside a course, the labour and the "
  "cost of use and adoption are priced below with two hourly rates (employer cost, 225 working hours per month): "
  "**A** = the 2026 minimum wage, gross 33,030 TL per month {cite:minwage}, with the employer's social security "
  "(21.75%) and unemployment insurance (2%) shares {cite:sgk} 40,874.63 TL or 181.7 TL/h, a lower bound for student "
  "or intern work; **B** = a junior software engineer, net about 60,000 TL per month and employer cost about 1.6 × net, "
  "426.7 TL/h. B is conservative: the official average for professional occupations, 409,767 TL gross per year in 2023 "
  "{cite:tuik}, raised by the growth of the minimum wage from 13,414.50 TL (November 2023) {cite:minwage23} to "
  "33,030 TL, gives about 84,100 TL gross per month or about 462 TL/h at employer cost. Values marked 'estimate' are the team's estimates, not measurements.", align="justify")
h3("Development effort (shadow cost)")
table(["Team member", "Hours (estimate)", "Rate A", "Rate B"], [
    ["Erin Su ÖZ", "60", "10,900 TL", "25,600 TL"], ["Ömer Altan ÜNAL", "40", "7,267 TL", "17,067 TL"],
    ["Esma Sultan DOĞAN", "40", "7,267 TL", "17,067 TL"], ["Meva Amine YILDIZ", "40", "7,267 TL", "17,067 TL"],
    ["Atakan Eren ERDİNÇ", "20", "3,633 TL", "8,533 TL"],
    ["**Total**", "**200**", "**36,333 TL**", "**85,333 TL**"],
], [3.4, 2.0, 2.4, 2.4], caption="Development labour at two hourly rates (hours split by the agreed contribution shares)",
    key="labour", size=9.5)
p("Computer time adds little: about 30 h of validation runs (estimate) at about 150 W is 4.5 kWh, about 22 TL at an "
  "assumed 5 TL/kWh. The five datasets take 82 GB on a disk the team already had.", align="justify")
h3("Cost per night of use")
p("{tab:opcost} prices one night of use.", align="justify")
table(["Item", "Basis", "Rate A", "Rate B"], [
    ["Computer time and energy", "15.4 s per night on an 8 GB laptop (T6), about 65 W", "≈ 0.001 TL", "≈ 0.001 TL"],
    ["Reading the report", "At most 3 min, the allowance in the usability session (T5); an upper bound", "9 TL", "21 TL"],
    ["For scale: manual scoring of one night", "up to 2 h by a technologist {cite:malhotra}; 71 min measured in one laboratory {cite:choo}; "
                                              "1.75 h used", "318 TL", "747 TL"],
], [3.0, 4.2, 1.5, 1.5], caption="Cost per night of use", key="opcost", size=9.5)
p("The product does not replace manual scoring: it adds about 3 min of reading to an automatically scored night and "
  "states which of its numbers can be reported. Manual scoring is shown only for scale; automatic scoring with "
  "technologist review already saves about 39 min per night in a sleep laboratory {cite:choo}.", align="justify")
h3("Adoption cost at a laboratory")
p("{tab:adopt} gives the one-time cost for a laboratory that adopts the tool.", align="justify")
table(["Situation", "Hours", "Rate A", "Rate B"], [
    ["15 nights already scored in the archive: export the files, run the calibrate command (estimate 2 h)", "2",
     "363 TL", "853 TL"],
    ["15 nights must be scored first (15 × 1.75 h) plus export and calibration", "28.25", "5,132 TL", "12,053 TL"],
], [6.2, 1.0, 1.5, 1.5], caption="One-time site calibration (15 locally scored nights, Section 7.3)", key="adopt",
    size=9.5)
p("Sleep laboratories score their nights manually as routine, so calibration can usually be done from the archive for a "
  "few hundred lira. If new scoring is needed, the cost equals scoring 15 nights by hand, which pays off only for a "
  "laboratory that will analyse many more than 15 nights automatically. **Maintenance:** library versions are pinned, "
  "so re-validation (tests and a re-run on the development data, about 8 h, estimate) is needed only after a deliberate "
  "upgrade: 1,453 TL (A) or 3,413 TL (B).", align="justify")

# =========================================================================================== 10 Project management
h1("10", "Project Management and Teamwork", page_break=False)
h2("10.1  Planned versus actual timeline")
p("{tab:time} compares the planned and the actual timeline.", align="justify")
table(["Week(s)", "Planned milestone", "What actually happened", "Delay and reason"], [
    ["5", "Proposal (Assignment 1)", "Submitted on GenoGuard; project changed to Sleep Report Card with the instructor's "
                                     "approval", "Topic change"],
    ["6–8", "Concept analysis; Assignment 2", "Revised proposal and Assignment 2 submitted 2 Dec; rules frozen", "≈ 1 week"],
    ["9–10", "Library, stager choice, wording", "Library, YASA trial, v2, quality gate, UCDDB and DOD-H runs, v2.1",
     "On time"],
    ["11", "Nested validation, interface", "Leakage audit and nested CV (v3); interface built 10–11 Dec", "Interface "
                                                                                                         "≈ 1 week late"],
    ["12", "UCDDB run, usability, error modes", "UCDDB moved to development; DOD-O and HMC run instead; C6 done; error "
                                                "modes by SE and MBG", "Plan changed (better test)"],
    ["13", "Report, demonstration", "Final report from the five discipline sections", "—"],
], [1.0, 2.6, 4.6, 2.0], caption="Planned versus actual timeline", key="time", size=9.5)
h2("10.2  Individual contributions")
p("{tab:contrib} lists each member's contribution and the agreed share.", align="justify")
table(["Team member", "Disc.", "Specific contribution (design, build, test, report sections)", "Share %", "Signature"], [
    ["Erin Su ÖZ", "SE", "Pilot and trust-layer library (F1–F7); validation workbench (F9); leakage audit; nested "
                         "selection and v3; DOD-O and HMC runs; requirement tests R9–R11; coordination from 8 Dec; "
                         "SE section; report Sections 5–7", "30", sig("erin", 0.9, 1.7)],
    ["Ömer Altan ÜNAL", "SE", "Streamlit page and reading layer (F8); packaging (pyproject, sleeprc command); pytest "
                              "set-up; metric and interface tests; C7 timing on an 8 GB laptop; SE interface section", "20", sig("omer", 0.9, 1.7)],
    ["Esma Sultan DOĞAN", "IE", "Frozen rule sheet; IE criteria and pass rules in the UCDDB, DOD-O and HMC test plans; "
                                "proportional-bias analysis (Bland–Altman regression, Section 7.3); C1–C8 status table; "
                                "schedule and risk register; IE section", "20", sig("esma", 0.9, 1.7)],
    ["Meva Amine YILDIZ", "BME", "AASM definition sheet and R&K mapping; label, warning and rejection texts; C6 protocol, "
                                 "session and results; C8 checklist; BME section", "20", sig("meva", 0.9, 1.7)],
    ["Atakan Eren ERDİNÇ", "MBG", "Temazepam hypotheses H1–H7; C5 metric selection; biological interpretation of the "
                                  "drug study; MBG section", "10", sig("atakan", 0.9, 1.7)],
], [2.0, 0.7, 5.3, 0.9, 1.3], caption="Individual contributions (shares agreed by the team; total 100%)",
    key="contrib", size=9.5)
h2("10.3  Risk register outcome")
p("{tab:risk} shows how the risks in the register turned out.", align="justify")
table(["Risk (from Assignment 2)", "Occurred?", "Action taken", "Lesson learned"], [
    ["Thresholds set after seeing the pilot are optimistic", "Yes", "Leakage audit, nested CV, two independent tests",
     "Audit your own pipeline before claiming results"],
    ["The second hospital differs", "Yes", "Reported as found; site calibration tested", "Transfer fails on offset, "
                                                                                          "not spread"],
    ["YASA hard to integrate", "No", "Became half of the stager", "Interfaces make swaps cheap"],
    ["Two-night comparison overstates changes", "Yes", "Individual display off; group reference", "Too few events to "
                                                                                                  "validate in 22 pairs"],
    ["Users misread labels", "Partly", "Wording tested; C6 8/10; sentence added for Q3", "Group references are hardest"],
    ["Only four build weeks", "Yes", "Stretch goals dropped", "Freeze early, test once"],
], [3.0, 1.1, 3.1, 3.0], caption="Risk register outcome", key="risk", size=9.5)
h2("10.4  Use of software and AI tools")
p("{tab:ai} lists the software and AI tools used and how their output was checked.", align="justify")
table(["Tool", "Used for", "How the output was checked"], [
    ["Python, LightGBM, YASA, scikit-learn, Streamlit, Git", "Product, analysis, interface, version control",
     "25 automated tests; reproduction of pilot numbers"],
    ["Claude (Anthropic), via Claude Code", "Writing and running analysis code, the library and tests; the leakage audit; "
     "drafting and editing report sections and this report; formatting", "Every number recomputed by scripts in the "
     "repository and committed; results cross-checked between scripts; teammates reviewed their own sections; bugs found "
     "by the tests (e.g. DOD alignment) were reported, not hidden"],
    ["Microsoft Word, Chrome PDF printing, matplotlib", "Report layout and figures", "Visual check of every figure "
                                                                                    "against its data file"],
], [2.8, 3.8, 3.6], caption="Software and AI tools", key="ai", size=9.5)

# =========================================================================================== 11 Conclusions
h1("11", "Conclusions and Future Work")
h2("11.1  Achievement of objectives")
p("{tab:achieve} summarises how far each objective was achieved.", align="justify")
table(["#", "Objective (Section 1.3)", "Achieved?", "Evidence"], [
    ["O1", "TST and SE agreement", "Partly", "Development pass; independent tests fail on bias ({tab:indep})"],
    ["O2", "Ranges and labels hold out of sample", "Partly", "REM, SOL, N3 (DOD-O) and HMC TST C4 pass; TST/SE "
                                                             "coverage 75–81%"],
    ["O3", "≤ 60 s; bad files rejected", "Yes", "≈ 15 s on an 8 GB laptop; 10/10 rejected ({tab:tests})"],
    ["O4", "Understood, no medical claim", "Yes", "C6 8/10; C8 0 claims, checklist signed off"],
    ["O5", "Individual change only where validated", "Yes", "Display off with labelled group reference"],
], [0.6, 3.6, 1.2, 4.8], caption="Achievement of objectives", key="achieve", size=10)
h2("11.2  Conclusions")
box("The product works as a trust layer: it turns an EDF night into a report in about 15 seconds on an 8 GB laptop, rejects unsuitable "
    "files, and 8 of 10 first-time users read its labels correctly. On data never used to build it, its night-to-night "
    "error is as large as the disagreement between human experts and its stage agreement exceeds a single expert's on "
    "DOD-O. It does not meet the absolute-accuracy criterion in new populations: total sleep time is shifted by +17.5 "
    "min in apnoea patients and −18.9 min in a new hospital. Despite these population-specific biases, "
    "within-person changes agreed well with the experts' at group level in the drug study (r = 0.91 for TST), although "
    "individual two-night changes are not validated, and absolute values need local calibration (about 15 nights, an experimental recommendation). Its main limitations are the reference scoring, the EEG + EOG input (no chin EMG), SE ranges that are "
    "too narrow for low-efficiency nights, and reliable labels that come from the development data and fall short of C4 "
    "for SE in both independent tests.")
h2("11.3  Future work and recommendations")
bullets(["**Add chin EMG as a third channel** to separate quiet wake from N1, the main error source in both independent "
         "tests; re-run nested selection and test on a new dataset.",
         "**Make site calibration estimate the range width as well as the offset**, re-derive the labels from the "
         "locally scored nights, and confirm the 15-night recommendation at a real laboratory.",
         "**Re-derive the hard-night threshold per site** (it flags 60% of HMC nights) and make the SE range depend on "
         "the SE level (proportional bias).",
         "**Run the library from the page** so the user needs one step, and repeat C6 with sleep researchers.",
         "**Reduce the personal details in the JSON report** (file path, recording start) before any data sharing."])
h2("11.4  Reflection on the design process")
box("The team's biggest lesson came from the testing step: our own pilot contained a leak that made it look better "
    "than the product, and the honest numbers were worse. Freezing the rules, writing the test plan before downloading "
    "data and committing a blind run before scoring made it impossible to fool ourselves, and an evaluation bug was "
    "caught and reported instead of hidden. Working across disciplines meant that every decision had an owner: IE set "
    "the rules, BME the words and the usability test, MBG the hypotheses, SE the software. With more time we would have "
    "frozen the analysis window before the first external test, involved real sleep researchers in the usability test, "
    "and set up the shared repository so that every member could push from the start.")

# =========================================================================================== References
h1("", "References")
import report_content  # noqa: E402

for i, k in enumerate(R.ref_order, 1):
    p(f"[{i}]  {REFS[k]}", size=10, after=3)

# =========================================================================================== Appendices
h1("", "Appendices")
p("{tab:app} lists the appendices.", align="justify")
table(["Appendix", "Content", "Notes"], [
    ["A", "User manual", "Below"], ["B", "Source code", "Repository structure below"],
    ["C", "Schematics and PCB", "Not applicable (software-only)"], ["D", "Raw test data", "Result files below"],
    ["E", "Datasheet extracts", "Not applicable (no components)"],
    ["F", "Discipline sections", "Repository root: IE section Sleep_Report_Card_Industrial_Engineering_FINAL.pdf (criteria "
                                "status; proportional bias, pp. 7–9 and 12); SE, SE-interface, BME and MBG FINAL files"],
], [1.2, 3.2, 5.8], caption="Appendices", key="app", size=10)
report_content.appendix_a(R)
report_content.appendix_bd(R)

missing = [k for k in FIGS if k not in R.fig_order] + [k for k in TABS if k not in R.tab_order]
assert R.fig_order == FIGS and R.tab_order == TABS, (R.fig_order, R.tab_order, missing)
unused = [k for k in REFS if k not in R.ref_order]
R.save(OUT)
print("saved", OUT, "| figures", R.fig_n, "tables", R.tab_n, "equations", R.eq_n, "references", len(R.ref_order),
      "| unused refs:", unused)
