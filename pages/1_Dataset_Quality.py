import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import streamlit as st

from scheduler.services import DatasetService, build_dataset_capacity_precheck
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.formatting import (
    cohort_membership_dataframe,
    section_membership_dataframe,
    time_period_status_dataframe,
)
from scheduler.ui.state import get_configuration, get_dataset, initialize_state

initialize_state()
render_page_header(
    eyebrow="Workspace · Dataset",
    title="Data quality",
    description=(
        "Check whether the active dataset is structurally sound and ready "
        "for scheduling."
    ),
    help_content=(
        "Review semantic warnings and the capacity pre-check before you "
        "configure or run the scheduler. Cohort, section, and time-period "
        "views below are derived from your source records. Use Manage data "
        "to correct records, then return here to review the result."
    ),
)

dataset = get_dataset()
if dataset is None:
    st.info("Create or import a dataset before reviewing data quality.", title="Dataset required")
    st.page_link("pages/1_Dataset.py", label="Open Dataset", icon=":material/database:")
    st.stop()

st.page_link("pages/1_Dataset_Manage.py", label="Manage records", icon=":material/edit_note:")
configuration = get_configuration()
capacity_factor = configuration.capacity_factor if configuration is not None else 0.5
semantic_issues = DatasetService.semantic_issues(dataset, capacity_factor=capacity_factor)
summary = DatasetService.summarize(dataset)
missing_resources = [
    label
    for key, label in (
        ("departments", "departments"),
        ("sections", "sections"),
        ("students", "students"),
        ("examinations", "examinations"),
        ("rooms", "rooms"),
        ("time_periods", "time periods"),
        ("timeslots", "timeslots"),
    )
    if summary[key] == 0
]
if semantic_issues:
    st.warning(
        f"{len(semantic_issues)} data quality issue(s) need review before scheduling.",
        title="Review these issues",
    )
    issues_df = pd.DataFrame(
        [
            {
                "Issue": issue.code.replace("_", " ").title(),
                "What to check": issue.message,
                "Affected records": ", ".join(issue.entities),
            }
            for issue in semantic_issues
        ],
        columns=["Issue", "What to check", "Affected records"],
    )
    st.dataframe(
        issues_df,
        width="stretch",
        hide_index=True,
        alt="Data quality issues and the affected dataset records.",
    )
    for issue in semantic_issues:
        targets = []
        if issue.code == "ENROLLMENT_POLICY_VIOLATION":
            targets = [
                ("Students", issue.entities[0]),
                ("Examinations", issue.entities[1]),
            ]
        elif issue.code == "NO_ELIGIBLE_TIMESLOT" and issue.entities:
            targets = [("Examinations", issue.entities[0])]
        elif issue.code == "ZERO_USABLE_CAPACITY" and issue.entities:
            targets = [("Rooms", issue.entities[0])]
        if targets:
            with st.container(horizontal=True):
                st.caption(issue.message)
                for resource, entity_id in targets:
                    st.page_link(
                        "pages/1_Dataset_Manage.py",
                        label=f"Edit {resource[:-1]} {entity_id}",
                        icon=":material/edit_note:",
                        query_params={"resource": resource, "search": entity_id},
                    )
elif not missing_resources:
    st.success("Structural and semantic validation passed.", title="Dataset checks passed")

if missing_resources:
    st.warning(
        "Add records for the following before running the scheduler: "
        + ", ".join(missing_resources)
        + ".",
        title="Dataset needs records",
    )

enrolled_exam_ids = {
    exam_id for student in dataset.students for exam_id in student.exam_ids
}
zero_enrollment_exam_ids = sorted(
    exam.id for exam in dataset.examinations if exam.id not in enrolled_exam_ids
)
if zero_enrollment_exam_ids:
    st.info(
        "These examinations have no enrolled students and will be scheduled "
        "with empty room allocations: " + ", ".join(zero_enrollment_exam_ids),
        title="Examinations without enrollments",
    )

st.subheader("Capacity pre-check", icon=":material/balance:")
st.caption(
    "Compares usable room seats across all timeslots with the total number "
    "of student-exam sittings. Scheduling conflicts and timing rules still apply."
)
capacity = build_dataset_capacity_precheck(dataset, capacity_factor)
render_metric_grid(
    [
        MetricSpec("Usable seat-slots", capacity.usable_seat_slots),
        MetricSpec("Student-exam sittings", capacity.student_exam_sittings),
        MetricSpec("Largest exam", capacity.largest_exam_enrollment),
        MetricSpec("Largest usable room", capacity.largest_room_usable_capacity),
    ]
)
capacity_notes = []
if not capacity.aggregate_capacity_sufficient:
    capacity_notes.append(
        "Aggregate usable seat-slots are below the total student-exam sittings. Add rooms or timeslots, or adjust the capacity factor."
    )
if capacity.requires_room_splitting:
    capacity_notes.append(
        "The largest examination exceeds the largest usable room and needs room splitting."
    )
if capacity_notes:
    st.warning(" ".join(capacity_notes), title="Capacity needs attention")
else:
    st.caption(
        "Aggregate capacity covers the current sittings and the largest exam "
        "fits in the largest room. Other scheduling constraints still apply."
    )

st.subheader("Derived cohort and section views", icon=":material/account_tree:")
st.caption(
    "These read-only views summarize how departments, academic years, "
    "sections, students, and examinations relate. The source records remain editable in Manage data."
)
view = st.segmented_control(
    "Membership view",
    ["Cohort membership", "Section membership"],
    default="Cohort membership",
    key="quality_membership_view",
)
if view == "Section membership":
    membership = section_membership_dataframe(dataset)
    membership_alt = "Section membership with department, academic year, students, and examinations."
else:
    membership = cohort_membership_dataframe(dataset)
    membership_alt = "Derived cohort membership with department, academic year, sections, students, and examinations."
if membership.empty:
    st.info("No derived membership records are available yet.")
else:
    st.dataframe(
        membership,
        width="stretch",
        hide_index=True,
        alt=membership_alt,
    )

st.subheader("Time period references", icon=":material/schedule:")
st.caption(
    "Referenced periods cannot be changed until their timeslots are updated or removed."
)
period_status = time_period_status_dataframe(dataset)
if period_status.empty:
    st.info("No time periods are present in the active dataset.")
else:
    st.dataframe(
        period_status,
        width="stretch",
        hide_index=True,
        alt="Time period usage with reference counts and resolved date ranges.",
    )
