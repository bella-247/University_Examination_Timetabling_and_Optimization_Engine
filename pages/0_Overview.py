import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from scheduler.infrastructure import EngineConfiguration
from scheduler.services import (
    DatasetService,
    SchedulingService,
    summarize_dataset,
)
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.components.status_badge import render_status_badge
from scheduler.ui.formatting import scheduling_status_style
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    get_latest_run,
    initialize_state,
    save_configuration,
    set_dataset,
    set_latest_run,
)

initialize_state()

render_page_header(
    eyebrow="Workspace",
    title="Overview",
    description=(
        "Readiness, latest results, and the next step for the current "
        "examination scheduling workspace."
    ),
    help_content=(
        "Use this page to see what is ready and where the current scheduling "
        "run stands. Follow the next-step link in Readiness: create or review "
        "the dataset, save a configuration, or open the latest timetable."
    ),
)

dataset = get_dataset()
configuration = get_configuration()
latest_run = get_latest_run()
summary = summarize_dataset(dataset) if dataset is not None else None
semantic_issues = (
    DatasetService.semantic_issues(dataset) if dataset is not None else ()
)
required_dataset_parts = (
    "departments",
    "sections",
    "students",
    "examinations",
    "rooms",
    "time_periods",
    "timeslots",
)
missing_dataset_parts = [
    item.replace("_", " ")
    for item in required_dataset_parts
    if summary is not None and summary[item] == 0
]
data_ready = (
    dataset is not None
    and not semantic_issues
    and not missing_dataset_parts
)
total_exams = summary["examinations"] if summary else 0
scheduled_exams = (
    latest_run.evaluation.scheduled_examinations
    if latest_run is not None
    else 0
)
completion = scheduled_exams / total_exams if total_exams else 0.0
completion = max(0.0, min(1.0, completion))

render_metric_grid(
    [
        MetricSpec(
            "Examinations",
            total_exams,
            "Examinations in the loaded dataset.",
        ),
        MetricSpec(
            "Students",
            summary["students"] if summary else 0,
            "Registered students in the loaded dataset.",
        ),
        MetricSpec(
            "Rooms",
            summary["rooms"] if summary else 0,
            "Available rooms in the loaded dataset.",
        ),
        MetricSpec(
            "Scheduled",
            scheduled_exams,
            "Examinations placed in the latest run.",
        ),
    ]
)

with st.container(border=True):
    progress_header, percent_col = st.columns(
        [4, 1],
        vertical_alignment="center",
    )
    with progress_header:
        st.markdown("**Scheduling progress**")
    with percent_col:
        st.markdown(f"**{completion:.0%}**")
    st.progress(completion)
    if latest_run is not None:
        st.caption(
            f"{scheduled_exams} of {total_exams} examinations assigned "
            f"in the latest run "
            f"({scheduling_status_style(latest_run.status).label})."
        )
    elif dataset is not None:
        st.caption(
            "Dataset loaded. Save a configuration and run the scheduler "
            "to populate the timetable."
        )
    else:
        st.caption("No dataset loaded yet.")

activity_col, readiness_col = st.columns(2, gap="large")
with activity_col:
    st.subheader("Latest run", icon=":material/history:")
    if latest_run is None:
        st.info(
            "No scheduling run yet. Load a dataset, save a configuration, "
            "and run the scheduler to see results.",
            title="No run available",
        )
    else:
        with st.container(border=True):
            with st.container(horizontal=True):
                render_status_badge(latest_run.status)
                render_status_badge(
                    latest_run.evaluation.policy_status,
                    kind="policy",
                )
            st.write(f"Algorithm: **{latest_run.algorithm}**")
            st.caption(
                f"Objective total: "
                f"{latest_run.evaluation.objective_total:.4f} · "
                f"Hard violations: "
                f"{latest_run.evaluation.hard_violation_count} · "
                f"Runtime: "
                f"{latest_run.evaluation.execution_time_seconds:.4f} s"
            )
            if latest_run.reason:
                st.caption(latest_run.reason)

with readiness_col:
    st.subheader("Readiness", icon=":material/checklist:")
    with st.container(border=True):
        result_style = (
            scheduling_status_style(latest_run.status)
            if latest_run is not None
            else None
        )
        readiness_items = [
            (
                "Dataset",
                "Loaded" if dataset is not None else "Not loaded",
                "green" if dataset is not None else "gray",
            ),
            (
                "Data quality",
                "Ready"
                if data_ready
                else (
                    "Needs review"
                    if dataset is not None and semantic_issues
                    else "Incomplete"
                    if dataset is not None
                    else "Waiting"
                ),
                "green"
                if data_ready
                else "orange"
                if dataset is not None
                else "gray",
            ),
            (
                "Configuration",
                "Configured" if configuration is not None else "Not saved",
                "green" if configuration is not None and data_ready else "gray",
            ),
            (
                "Scheduling engine",
                "Ready" if configuration is not None and data_ready else "Waiting",
                "blue" if configuration is not None and data_ready else "gray",
            ),
            (
                "Results",
                result_style.label if result_style else "Not available",
                result_style.tone if result_style else "gray",
            ),
        ]
        for label, status_text, tone in readiness_items:
            label_col, status_col = st.columns(
                [3, 1],
                vertical_alignment="center",
            )
            with label_col:
                st.write(label)
            with status_col:
                st.badge(status_text, color=tone)

st.subheader("Next step", icon=":material/arrow_forward:")
if dataset is None:
    with st.container(border=True):
        st.markdown("**Quick start · default demo**")
        st.caption(
            "Generate the default demo dataset, save the default engine "
            "configuration, and run the scheduler in one step."
        )
        quick_start_clicked = st.button(
            "Load demo & run",
            icon=":material/bolt:",
            type="primary",
            key="overview_quick_start",
        )
    if quick_start_clicked:
        try:
            demo_dataset = DatasetService.create_synthetic(
                department_count=2,
                sections_per_department=2,
                students_per_section=10,
                examinations_per_department=2,
                room_count=3,
                scheduling_days=3,
                seed=7,
            )
            configuration = EngineConfiguration()
            problem = configuration.build_problem(demo_dataset)
            with st.spinner("Loading demo dataset and running scheduler..."):
                result = SchedulingService(problem, configuration).run(
                    algorithm=configuration.algorithm,
                    optimize=configuration.enable_simulated_annealing,
                )
        except Exception as error:
            st.error(f"Quick start failed: {error}")
        else:
            set_dataset(demo_dataset)
            save_configuration(configuration, problem)
            set_latest_run(result)
            st.switch_page("pages/3_Results.py")
    st.info(
        "Or load a JSON dataset or generate a custom demo dataset.",
        title="Load a dataset",
    )
    st.page_link(
        "pages/1_Dataset.py",
        label="Go to Dataset",
        icon=":material/database:",
    )
elif configuration is None:
    if not data_ready:
        detail = (
            f"{len(semantic_issues)} data quality issue(s) need attention."
            if semantic_issues
            else "Missing records: " + ", ".join(missing_dataset_parts) + "."
        )
        st.info(
            f"Review the dataset before configuring the scheduler. {detail}",
            title="Check data quality first",
        )
        st.page_link(
            "pages/1_Dataset_Quality.py",
            label="Review data quality",
            icon=":material/task_alt:",
        )
    else:
        st.info(
            "Dataset checks passed. Configure capacity, search, and "
            "optimization parameters, then run the scheduler.",
            title="Configure the engine",
        )
        st.page_link(
            "pages/2_Configuration.py",
            label="Go to Configuration",
            icon=":material/tune:",
        )
elif not data_ready:
    st.info(
        "The saved configuration is based on a dataset that needs review. "
        "Resolve data quality issues before running the scheduler.",
        title="Review data quality",
    )
    st.page_link(
        "pages/1_Dataset_Quality.py",
        label="Review data quality",
        icon=":material/task_alt:",
    )
elif latest_run is None:
    st.info(
        "Configuration saved. Run the scheduler to generate and validate a "
        "timetable.",
        title="Run the scheduler",
    )
    st.page_link(
        "pages/3_Results.py",
        label="Open timetable",
        icon=":material/calendar_view_week:",
    )
else:
    st.success(
        "A validated scheduling run is available to inspect and compare.",
        title="Ready to review",
    )
    action_col, secondary_col = st.columns(2)
    with action_col:
        st.page_link(
            "pages/3_Results.py",
            label="Open timetable",
            icon=":material/calendar_view_week:",
        )
    with secondary_col:
        st.page_link(
            "pages/4_Evaluation.py",
            label="Compare algorithms",
            icon=":material/analytics:",
        )
