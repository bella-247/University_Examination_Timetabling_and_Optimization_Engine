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
for column, (label, value, description) in zip(st.columns(4), metrics):
    with column:
        st.metric(label=label, value=value, help=description, border=True)

st.subheader("Scheduling Progress")
progress_col, percentage_col = st.columns([4, 1], vertical_alignment="center")
with progress_col:
    st.progress(completion)
    if latest_run is None:
        st.caption("No timetable has been generated yet.")
    else:
        st.caption(
            f"{scheduled_exams} of {total_exams} examinations assigned "
            f"in the latest run ({latest_run.status.value})."
        )
with percentage_col:
    st.metric("Completion", f"{completion:.0%}", border=True)

st.subheader("System Activity")
activity_col, status_col = st.columns(2, gap="large")
with activity_col:
    st.markdown("**Recent Activity**")
    if latest_run is None:
        st.info(
            "No scheduling run yet. Load a dataset, save a configuration, "
            "and run the scheduler to see activity."
        )
    else:
        st.write(f"Latest algorithm: **{latest_run.algorithm}**")
        st.write(f"Status: **{latest_run.status.value}**")
        st.write(
            f"Objective total: **{latest_run.evaluation.objective_total:.4f}**"
        )
        st.write(
            f"Runtime: **{latest_run.evaluation.execution_time_seconds:.4f} s**"
        )
        if latest_run.reason:
            st.caption(latest_run.reason)

with status_col:
    st.markdown("**System Readiness**")
    status_items = [
        (
            "Dataset",
            "Loaded" if dataset is not None else "Not loaded",
            "green" if dataset is not None else "gray",
        ),
        (
            "Configuration",
            "Configured" if configuration is not None else "Not saved",
            "green" if configuration is not None else "gray",
        ),
        (
            "Scheduling Engine",
            "Ready" if configuration is not None else "Waiting",
            "blue" if configuration is not None else "gray",
        ),
        (
            "Results",
            latest_run.status.value if latest_run is not None else "Not available",
            (
                "green"
                if latest_run is not None and latest_run.status.value == "SCHEDULED"
                else "orange"
                if latest_run is not None
                else "gray"
            ),
        ),
    ]
    for label, status_text, color in status_items:
        left, right = st.columns([2, 1], vertical_alignment="center")
        with left:
            st.write(label)
        with right:
            st.badge(status_text, color=color)

st.subheader("Next Step")
if dataset is None:
    st.info("Start by loading a JSON dataset or generating a demo dataset.")
    st.page_link("pages/1_Dataset.py", label="Go to Dataset", icon=":material/database:")
elif configuration is None or latest_run is None:
    st.info("Dataset is loaded. Configure parameters and run the scheduler.")
    st.page_link(
        "pages/2_Configuration.py",
        label="Go to Configuration",
        icon=":material/tune:",
    )
else:
    st.success("A scheduling run is available. Inspect the timetable or compare algorithms.")
    col_a, col_b = st.columns(2)
    with col_a:
        st.page_link(
            "pages/3_Results.py",
            label="View Results",
            icon=":material/calendar_view_week:",
        )
    with col_b:
        st.page_link(
            "pages/4_Evaluation.py",
            label="Open Evaluation",
            icon=":material/analytics:",
        )

st.caption(
    f"Examination Scheduler · Overview · {datetime.now().strftime('%d %b %Y')}"
)
