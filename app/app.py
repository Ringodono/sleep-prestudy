"""Sleep Report Card: Week 10 Streamlit skeleton. Shows a sleeprc JSON report (one night or two-night comparison).

Run from the repository root:  pip install -e .[app]   then   streamlit run app/app.py
"""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reading import STAGES, parse  # noqa: E402

# R9: every label has text and an icon as well as a colour
LABEL_STYLE = {"reliable": ("Reliable", "green", "✔"), "caution": ("Interpret with caution", "orange", "⚠"),
               "not_eligible": ("Not eligible for a label", "gray", "–")}

st.set_page_config(page_title="Sleep Report Card", layout="wide")
st.title("Sleep Report Card")
# intended-use statement (C8: FDA General Wellness S14, EU MDR S16; wording from the BME section); body text for
# contrast (R9: grey captions measured 3.1:1)
st.markdown("*Research prototype for exploring sleep data; not a medical device and not for diagnosis or treatment.*")

# ---- choose a report -------------------------------------------------------------------------------------------------
examples = sorted((ROOT / "examples").glob("*.json"))
with st.sidebar:
    st.header("Report")
    uploaded = st.file_uploader("Open a report (JSON from python -m sleeprc)", type="json")
    choice = None if uploaded else st.selectbox("…or an example", examples, format_func=lambda p: p.name)
if uploaded:
    raw, source = uploaded.getvalue(), uploaded.name
elif choice:
    raw, source = choice.read_bytes(), choice.name
else:
    st.info("No report selected.")
    st.stop()

try:
    report = parse(raw)
except (ValueError, KeyError, TypeError) as e:
    st.error(f"Could not read {source} as a sleeprc report: {e}")
    st.stop()
for note in report.notes:
    st.warning(note)
if report.encoding_note:
    st.caption(report.encoding_note)
st.caption(f"{source} · rules {report.rules_version} · schema {report.schema_version}")


# ---- one night -----------------------------------------------------------------------------------------------------
def show_night(night):
    st.caption(f"Recording start {night.recording_start} · analysed window {night.window_minutes:.0f} min · "
               f"stager {night.stager}")
    for w in night.warnings:
        st.warning(w)
    if not night.quality_passed:
        st.error(night.withheld_text or "Recording quality is insufficient for a report.")
        return
    if night.hard_night and night.difficulty_text:
        st.info(night.difficulty_text)

    for m in night.metrics:
        name, colour, icon = LABEL_STYLE.get(m.label, (m.label, "gray", ""))
        unit = "%" if m.unit == "points" else m.unit  # values in %, errors in percentage points (label texts)
        c1, c2, c3 = st.columns([2, 2, 5])
        c1.metric(m.name, f"{m.value:g} {unit}")
        c2.markdown(f"**90% range**  \n{m.low:g} to {m.high:g} {unit}")
        c3.markdown(f":{colour}[**{icon} {name}**]  \n{m.label_text}")

    if night.hypnogram:
        # Conventional hypnogram: W at the top, then REM, N1, N2, N3 going down.
        order = ["W", "REM", "N1", "N2", "N3"]
        depth = {s: i for i, s in enumerate(order)}
        df = pd.DataFrame({"minute": [i / 2 for i in range(len(night.hypnogram))],
                           "level": [depth[STAGES[s]] for s in night.hypnogram]})
        labels = "[" + ",".join(f"'{s}'" for s in order) + "][datum.value]"
        chart = (alt.Chart(df).mark_line(interpolate="step-after", strokeWidth=1.5)
                 .encode(x=alt.X("minute:Q", title="Minutes from start of window"),
                         y=alt.Y("level:Q", title=None, scale=alt.Scale(domain=[4, 0]),
                                 axis=alt.Axis(values=list(range(5)), labelExpr=labels, labelOverlap=False)))
                 .properties(height=220, title="Estimated hypnogram"))
        st.altair_chart(chart, width="stretch")


# ---- two nights ----------------------------------------------------------------------------------------------------
def show_changes(report):
    if report.changes is None:
        st.error(report.withheld_text or "Comparison withheld.")
        return
    st.caption("Night B minus night A.")
    for c in report.changes:
        with st.container(border=True):
            st.markdown(f"**{c.name}**")
            if c.validated:
                verdict = "change reported" if c.reported else "no change beyond the threshold"
                st.markdown(f"{c.change:+g} (threshold ±{c.threshold:g}): {verdict}")
            else:
                st.markdown(c.text or "Individual change interpretation has not been validated for this metric.")
                if c.cohort_mean is not None:
                    lo, hi = c.cohort_ci95
                    st.markdown(f"Reference group result: mean change {c.cohort_mean:+g} "
                                f"(95% CI {lo:g} to {hi:g}). {c.cohort_source or ''}  \n"
                                "**This is a group average, not this participant's change.**")


if len(report.nights) == 1:
    show_night(report.nights[0])
else:
    tab_a, tab_b, tab_c = st.tabs(["Night A", "Night B", "Change"])
    with tab_a:
        show_night(report.nights[0])
    with tab_b:
        show_night(report.nights[1])
    with tab_c:
        show_changes(report)
