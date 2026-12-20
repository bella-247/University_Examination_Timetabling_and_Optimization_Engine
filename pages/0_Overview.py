import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from scheduler.services import summarize_dataset
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    get_latest_run,
    initialize_state,
)

initialize_state()

st.title("Examination Scheduler")
st.caption("University examination timetabling and optimization system")
st.divider()

dataset = get_dataset()
configuration = get_configuration()
latest_run = get_latest_run()
summary = summarize_dataset(dataset) if dataset is not None else None
total_exams = summary["examinations"] if summary else 0
scheduled_exams = (
    latest_run.evaluation.scheduled_examinations
    if latest_run is not None
    else 0
)
completion = scheduled_exams / total_exams if total_exams else 0.0
completion = max(0.0, min(1.0, completion))

st.subheader("System Overview")
metrics = [
    ("Total Exams", str(total_exams), "Examinations in loaded dataset"),
    (
        "Students",
        str(summary["students"] if summary else 0),
        "Registered students",
    ),
    (
        "Available Rooms",
        str(summary["rooms"] if summary else 0),
        "Rooms in loaded dataset",
    ),
    (
        "Scheduled Exams",
        str(scheduled_exams),
        "Assignments in latest run",
    ),
]
columns = st.columns(4)
for column, (label, value, description) in zip(columns, metrics):
    with column:
        with st.container(border=True):
            st.metric(label=label, value=value)
            st.caption(description)

st.write("")
st.subheader("Scheduling Progress")
with st.container(border=True):
    progress_col, percentage_col = st.columns([4, 1])
    with progress_col:
        st.markdown("**Examination scheduling**")
        st.progress(completion)
        if latest_run is None:
            st.caption("No timetable has been generated yet.")
        else:
            st.caption(
                f"{scheduled_exams} of {total_exams} examinations assigned "
                f"in the latest run ({latest_run.status.value})."
            )
    with percentage_col:
        st.metric("Completion", f"{completion:.0%}")

st.write("")
st.subheader("System Activity")
activity_col, status_col = st.columns(2, gap="large")
with activity_col:
    with st.container(border=True):
        st.markdown("**Recent Activity**")
        st.caption("Latest operations performed by the system.")
        st.write("")
        if latest_run is None:
            st.info(
                "No scheduling run yet. Load a dataset, save a configuration, "
                "and run the scheduler to see activity."
            )
        else:
            st.write(f"Latest algorithm: **{latest_run.algorithm}**")
            st.write(f"Status: **{latest_run.status.value}**")
            st.write(
                "Objective total: "
                f"**{latest_run.evaluation.objective_total:.4f}**"
            )
            st.write(
                "Runtime: "
                f"**{latest_run.evaluation.execution_time_seconds:.4f} s**"
            )
            if latest_run.reason:
                st.caption(latest_run.reason)

with status_col:
    with st.container(border=True):
        st.markdown("**System Status**")
        st.caption("Current system readiness.")
        st.write("")
        status_items = [
            ("Dataset", "Loaded" if dataset is not None else "Not loaded"),
            (
                "Configuration",
                "Configured" if configuration is not None else "Not saved",
            ),
            (
                "Scheduling Engine",
                "Ready" if configuration is not None else "Waiting for configuration",
            ),
            (
                "Results",
                (
                    latest_run.status.value
                    if latest_run is not None
                    else "Not available"
                ),
            ),
        ]
        for label, status in status_items:
            left, right = st.columns([2, 1])
            with left:
                st.write(label)
            with right:
                st.caption(status)

st.write("")
st.subheader("Get Started")
with st.container(border=True):
    st.markdown("### Prepare your examination dataset")
    st.write(
        "Load a JSON dataset or generate a small demo dataset, save the "
        "configuration, then run the scheduling engine and inspect validation, "
        "evaluation, and exports."
    )
    st.page_link("pages/1_Dataset.py", label="Go to Dataset")
    st.page_link("pages/2_Configuration.py", label="Go to Configuration")
    st.page_link("pages/3_Results.py", label="Go to Results")
    st.page_link("pages/4_Evaluation.py", label="Go to Evaluation")

st.write("")
st.caption(
    f"Examination Scheduler · Overview · {datetime.now().strftime('%d %b %Y')}"
)
