import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from scheduler.services import (
    DatasetService,
    build_dataset_capacity_precheck,
)
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.formatting import (
    cohort_membership_dataframe,
    section_membership_dataframe,
    time_period_status_dataframe,
)
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    initialize_state,
    set_dataset,
)

initialize_state()

render_page_header(
    eyebrow="Workspace",
    title="Dataset",
    description=(
        "Load, inspect, and validate the academic data required by the "
        "examination scheduling engine."
    ),
)

dataset = get_dataset()

st.subheader("Import dataset")
st.caption(
    "Upload the complete dataset as a JSON document. CSV uploads are not "
    "supported because the dataset contains several related entities."
)
uploaded_file = st.file_uploader(
    "Choose a JSON dataset file",
    type=["json"],
    help="Supported format: JSON matching the dataset schema.",
    key="dataset_upload_file",
)
if uploaded_file is not None:
    st.caption(f"Selected file: {uploaded_file.name}")
    if st.button(
        "Validate and load uploaded dataset",
        type="primary",
        key="dataset_load_upload",
    ):
        try:
            loaded_dataset = DatasetService.load_bytes(
                uploaded_file.getvalue(),
                uploaded_file.name,
            )
            set_dataset(loaded_dataset)
            st.success(
                "Dataset loaded and structural validation passed: "
                f"{uploaded_file.name}"
            )
            st.rerun()
        except ValidationError as error:
            st.error("Dataset schema validation failed.")
            for issue in error.errors():
                location = ".".join(str(part) for part in issue["loc"])
                st.write(f"- **{location or 'dataset'}**: {issue['msg']}")
        except (ValueError, TypeError) as error:
            st.error(f"Unable to load dataset: {error}")

st.subheader("Generate demo dataset")
st.caption(
    "Create a reproducible small synthetic dataset to explore the workflow."
)
with st.container(border=True):
    row_one = st.columns(3)
    with row_one[0]:
        department_count = st.number_input(
            "Departments",
            min_value=1,
            max_value=10,
            value=2,
            step=1,
            key="dataset_demo_departments",
        )
    with row_one[1]:
        sections_per_department = st.number_input(
            "Sections per department",
            min_value=1,
            max_value=10,
            value=2,
            step=1,
            key="dataset_demo_sections_per_department",
        )
    with row_one[2]:
        students_per_section = st.number_input(
            "Students per section",
            min_value=1,
            max_value=200,
            value=10,
            step=1,
            key="dataset_demo_students_per_section",
        )
    row_two = st.columns(3)
    with row_two[0]:
        examinations_per_department = st.number_input(
            "Examinations per department",
            min_value=1,
            max_value=20,
            value=2,
            step=1,
            key="dataset_demo_examinations_per_department",
        )
    with row_two[1]:
        room_count = st.number_input(
            "Rooms",
            min_value=1,
            max_value=50,
            value=3,
            step=1,
            key="dataset_demo_rooms",
        )
    with row_two[2]:
        scheduling_days = st.number_input(
            "Scheduling days",
            min_value=1,
            max_value=30,
            value=3,
            step=1,
            key="dataset_demo_scheduling_days",
        )
    footer_left, footer_right = st.columns(
        [1, 2],
        vertical_alignment="bottom",
    )
    with footer_left:
        seed = st.number_input(
            "Random seed",
            min_value=0,
            max_value=2_147_483_647,
            value=7,
            step=1,
            key="dataset_demo_seed",
        )
    with footer_right:
        with st.container(horizontal=True, horizontal_alignment="right"):
            generate_demo = st.button(
                "Generate and load demo dataset",
                key="dataset_generate_demo",
            )
    if generate_demo:
        try:
            demo_dataset = DatasetService.create_synthetic(
                department_count=int(department_count),
                sections_per_department=int(sections_per_department),
                students_per_section=int(students_per_section),
                examinations_per_department=int(
                    examinations_per_department
                ),
                room_count=int(room_count),
                scheduling_days=int(scheduling_days),
                seed=int(seed),
            )
            set_dataset(demo_dataset)
            st.success("Demo dataset generated and loaded.")
            st.rerun()
        except ValueError as error:
            st.error(f"Unable to generate demo dataset: {error}")

if dataset is None:
    st.info(
        "No dataset is loaded yet. Upload a JSON dataset or generate a demo "
        "dataset above.",
        title="No dataset loaded",
    )
    st.stop()

st.subheader("Dataset overview", icon=":material/analytics:")
summary = DatasetService.summarize(dataset)
configuration = get_configuration()
capacity_factor = (
    configuration.capacity_factor if configuration is not None else 0.5
)
render_metric_grid(
    [
        MetricSpec("Departments", summary["departments"]),
        MetricSpec("Sections", summary["sections"]),
        MetricSpec("Students", summary["students"]),
        MetricSpec("Examinations", summary["examinations"]),
        MetricSpec("Rooms", summary["rooms"]),
        MetricSpec("Time periods", summary["time_periods"]),
        MetricSpec("Timeslots", summary["timeslots"]),
        MetricSpec("Enrollments", summary["enrollments"]),
    ]
)

capacity_precheck = build_dataset_capacity_precheck(
    dataset,
    capacity_factor,
)
st.subheader("Capacity pre-check", icon=":material/balance:")
st.caption(
    "Usable seat-slots are the sum of floor(room capacity × capacity "
    "factor) across rooms, multiplied by timeslots. Compare them with total "
    "student-exam sittings before running the scheduler."
)
render_metric_grid(
    [
        MetricSpec(
            "Usable seat-slots",
            capacity_precheck.usable_seat_slots,
            "Aggregate usable seats available across every timeslot.",
        ),
        MetricSpec(
            "Student-exam sittings",
            capacity_precheck.student_exam_sittings,
            "Total examination enrollments that need a seat.",
        ),
        MetricSpec(
            "Largest exam",
            capacity_precheck.largest_exam_enrollment,
            "Enrollment count of the largest single examination.",
        ),
        MetricSpec(
            "Largest usable room",
            capacity_precheck.largest_room_usable_capacity,
            "Usable capacity of the largest single room.",
        ),
    ]
)
capacity_notes = []
if not capacity_precheck.aggregate_capacity_sufficient:
    capacity_notes.append(
        "Aggregate usable seat-slots are below total student-exam sittings; "
        "add rooms or timeslots, or increase the capacity factor."
    )
if capacity_precheck.requires_room_splitting:
    capacity_notes.append(
        "The largest examination exceeds the largest single room's usable "
        "capacity and needs room splitting."
    )
if capacity_notes:
    st.warning(" ".join(capacity_notes), title="Capacity pre-check")
else:
    st.caption(
        "Nominal aggregate capacity covers student-exam sittings, and the "
        "largest examination fits in the largest usable room. Conflicts, "
        "availability, and timing constraints still apply."
    )

enrolled_exam_ids = {
    exam_id
    for item in dataset.students
    for exam_id in item.exam_ids
}
zero_enrollment_exam_ids = sorted(
    item.id
    for item in dataset.examinations
    if item.id not in enrolled_exam_ids
)
if zero_enrollment_exam_ids:
    st.info(
        "Examinations with no enrolled students remain schedulable with "
        "empty room allocations: "
        + ", ".join(zero_enrollment_exam_ids)
        + ".",
        title="Zero-enrollment examinations",
    )

semantic_issues = DatasetService.semantic_issues(
    dataset,
    capacity_factor=capacity_factor,
)
if semantic_issues:
    st.warning(
        f"Dataset loaded structurally, but {len(semantic_issues)} semantic "
        "issue(s) require attention before scheduling.",
        title="Semantic validation issues",
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Code": issue.code,
                    "Message": issue.message,
                    "Entities": ", ".join(issue.entities),
                }
                for issue in semantic_issues
            ]
        ),
        width="stretch",
        hide_index=True,
        alt="Dataset semantic validation issues with code, message, and "
        "affected entities.",
    )
else:
    st.success(
        "Structural and semantic validation passed.",
        title="Validation passed",
    )

st.download_button(
    "Download dataset JSON",
    data=dataset.model_dump_json(indent=2).encode("utf-8"),
    file_name="dataset.json",
    mime="application/json",
    key="dataset_download_json",
)

st.subheader("Derived cohorts and sections")
st.caption(
    "Cohorts are derived from the tuple (department_id, academic_year). "
    "They are read-only membership views, not independently editable "
    "entities, and sections/students remain the source of truth."
)
membership_view = (
    st.segmented_control(
        "Membership view",
        ["Cohort membership", "Section membership"],
        default="Cohort membership",
        key="dataset_membership_view",
        label_visibility="collapsed",
    )
    or "Cohort membership"
)
if membership_view == "Cohort membership":
    cohort_df = cohort_membership_dataframe(dataset)
    if cohort_df.empty:
        st.info("No cohorts are derived from the current dataset.")
    else:
        st.dataframe(
            cohort_df,
            width="stretch",
            hide_index=True,
            alt="Derived cohort membership with department, academic year, "
            "sections, students, and examinations.",
        )
else:
    section_df = section_membership_dataframe(dataset)
    if section_df.empty:
        st.info("No sections are present in the current dataset.")
    else:
        st.dataframe(
            section_df,
            width="stretch",
            hide_index=True,
            alt="Section membership with department, academic year, students, "
            "and examinations.",
        )

st.subheader("Referenced time periods")
st.caption(
    "A period referenced by at least one timeslot is shown as immutable; "
    "resolved intervals provide the actual dated start/end window used by "
    "timetable checks. Unreferenced periods have no resolved intervals yet."
)
period_status_df = time_period_status_dataframe(dataset)
if period_status_df.empty:
    st.info("No time periods are present in the current dataset.")
else:
    st.dataframe(
        period_status_df,
        width="stretch",
        hide_index=True,
        alt="Referenced time periods with immutability status, resolved "
        "interval counts, and earliest and latest resolved bounds.",
    )

st.subheader("Dataset contents", icon=":material/table_view:")
periods = {period.id: period for period in dataset.time_periods}
resources = {
    "Students": pd.DataFrame(
        [
            {
                "Student ID": item.id,
                "Name": item.name,
                "Section ID": item.section_id,
                "Exam count": len(item.exam_ids),
                "Exam IDs": ", ".join(item.exam_ids),
            }
            for item in dataset.students
        ]
    ),
    "Examinations": pd.DataFrame(
        [
            {
                "Exam ID": item.id,
                "Examination": item.name,
                "Department": item.department_id,
                "Year": item.academic_year,
                "Duration (min)": item.duration_minutes,
                "Eligible timeslots": (
                    "All"
                    if item.eligible_timeslot_ids is None
                    else (
                        "None"
                        if not item.eligible_timeslot_ids
                        else ", ".join(item.eligible_timeslot_ids)
                    )
                ),
            }
            for item in dataset.examinations
        ]
    ),
    "Rooms": pd.DataFrame(
        [
            {
                "Room ID": item.id,
                "Room name": item.name,
                "Physical capacity": item.physical_capacity,
                "Usable capacity": int(
                    item.physical_capacity * capacity_factor
                ),
                "Availability": (
                    "Unrestricted"
                    if item.available_intervals is None
                    else (
                        "Unavailable"
                        if not item.available_intervals
                        else "; ".join(
                            f"{interval.start_at.isoformat()} -> "
                            f"{interval.end_at.isoformat()}"
                            for interval in item.available_intervals
                        )
                    )
                ),
            }
            for item in dataset.rooms
        ]
    ),
    "Timeslots": pd.DataFrame(
        [
            {
                "Timeslot ID": item.id,
                "Date": item.date.isoformat(),
                "Period ID": item.period_id,
                "Period name": (
                    periods[item.period_id].name
                    if item.period_id in periods
                    else ""
                ),
                "Start": (
                    periods[item.period_id].start_time.strftime("%H:%M")
                    if item.period_id in periods
                    else ""
                ),
                "End": (
                    periods[item.period_id].end_time.strftime("%H:%M")
                    if item.period_id in periods
                    else ""
                ),
            }
            for item in dataset.timeslots
        ]
    ),
    "Sections": pd.DataFrame(
        [
            {
                "Section ID": item.id,
                "Section name": item.name,
                "Department": item.department_id,
                "Academic year": item.academic_year,
            }
            for item in dataset.sections
        ]
    ),
    "Departments": pd.DataFrame(
        [
            {"Department ID": item.id, "Department name": item.name}
            for item in dataset.departments
        ]
    ),
}
selected_resource = (
    st.segmented_control(
        "Select resource",
        options=list(resources.keys()),
        default="Students",
        key="dataset_resource_view",
        label_visibility="collapsed",
    )
    or "Students"
)
st.dataframe(
    resources[selected_resource],
    width="stretch",
    hide_index=True,
    alt=f"{selected_resource} records in the loaded dataset.",
)
