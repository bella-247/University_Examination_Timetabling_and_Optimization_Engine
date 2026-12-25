import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from scheduler.domain.models import (
    Examination,
    Room,
    Student,
    Timeslot,
)
from scheduler.services import (
    DatasetService,
    build_dataset_capacity_precheck,
)
from scheduler.services.dataset_editor import (
    add_examination,
    add_room,
    add_student,
    add_timeslot,
    delete_examination,
    delete_room,
    delete_student,
    delete_timeslot,
    update_examination,
    update_room,
    update_student,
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
    get_dataset_name,
    initialize_state,
    is_dataset_dirty,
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
            set_dataset(loaded_dataset, name=uploaded_file.name, dirty=False)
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
            set_dataset(
                demo_dataset,
                name=f"demo_seed_{int(seed)}.json",
                dirty=True,
            )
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

with st.expander("Edit dataset records", icon=":material/edit:"):
    st.caption(
        "Add, update, or remove rooms, examinations, students/enrollments, "
        "and timeslots. Every change is validated immediately against domain "
        "constraints; download the updated JSON below to persist it."
    )
    edit_tabs = st.tabs(
        ["Rooms", "Examinations", "Students", "Timeslots"]
    )
    with edit_tabs[0]:
        room_mode = st.radio(
            "Room action",
            ["Add room", "Update room", "Delete room"],
            horizontal=True,
            key="edit_room_mode",
        )
        if room_mode == "Add room":
            with st.form("form_add_room"):
                c1, c2, c3 = st.columns(3)
                rid = c1.text_input("Room ID", value=f"R{len(dataset.rooms) + 1:03d}")
                rname = c2.text_input("Name", value=f"Room {len(dataset.rooms) + 1}")
                rcap = c3.number_input("Physical capacity", min_value=1, value=40, step=1)
                if st.form_submit_button("Add room", type="primary"):
                    try:
                        updated = add_room(
                            dataset,
                            Room(id=rid.strip(), name=rname.strip(), physical_capacity=int(rcap)),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Added room '{rid.strip()}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif room_mode == "Update room" and dataset.rooms:
            sel_rid = st.selectbox(
                "Select room",
                [r.id for r in dataset.rooms],
                key="edit_room_select",
            )
            cur_room = next(r for r in dataset.rooms if r.id == sel_rid)
            with st.form("form_update_room"):
                c1, c2 = st.columns(2)
                rname = c1.text_input("Name", value=cur_room.name)
                rcap = c2.number_input(
                    "Physical capacity",
                    min_value=1,
                    value=int(cur_room.physical_capacity),
                    step=1,
                )
                if st.form_submit_button("Save room", type="primary"):
                    try:
                        updated = update_room(
                            dataset,
                            cur_room.model_copy(
                                update={"name": rname.strip(), "physical_capacity": int(rcap)}
                            ),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Updated room '{sel_rid}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif room_mode == "Delete room" and dataset.rooms:
            del_rid = st.selectbox(
                "Select room to delete",
                [r.id for r in dataset.rooms],
                key="delete_room_select",
            )
            confirm_del_room = st.checkbox(
                f"Confirm deleting room '{del_rid}'",
                key="confirm_delete_room",
            )
            if st.button("Delete room", disabled=not confirm_del_room, key="btn_delete_room"):
                try:
                    updated = delete_room(dataset, del_rid)
                    set_dataset(updated, dirty=True)
                    st.success(f"Deleted room '{del_rid}'.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

    with edit_tabs[1]:
        exam_mode = st.radio(
            "Examination action",
            ["Add examination", "Update examination", "Delete examination"],
            horizontal=True,
            key="edit_exam_mode",
        )
        dept_ids = [d.id for d in dataset.departments]
        if exam_mode == "Add examination" and dept_ids:
            with st.form("form_add_exam"):
                c1, c2, c3, c4 = st.columns(4)
                eid = c1.text_input("Exam ID", value=f"EX{len(dataset.examinations) + 1:03d}")
                ename = c2.text_input("Name", value=f"Examination {len(dataset.examinations) + 1}")
                edur = c3.number_input("Duration (min)", min_value=15, value=120, step=15)
                edept = c4.selectbox("Department", dept_ids)
                eyear = st.number_input("Academic year", min_value=1, value=1, step=1)
                if st.form_submit_button("Add examination", type="primary"):
                    try:
                        updated = add_examination(
                            dataset,
                            Examination(
                                id=eid.strip(),
                                name=ename.strip(),
                                duration_minutes=int(edur),
                                department_id=edept,
                                academic_year=int(eyear),
                            ),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Added examination '{eid.strip()}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif exam_mode == "Update examination" and dataset.examinations:
            sel_eid = st.selectbox(
                "Select examination",
                [e.id for e in dataset.examinations],
                key="edit_exam_select",
            )
            cur_exam = next(e for e in dataset.examinations if e.id == sel_eid)
            with st.form("form_update_exam"):
                c1, c2 = st.columns(2)
                ename = c1.text_input("Name", value=cur_exam.name)
                edur = c2.number_input(
                    "Duration (min)",
                    min_value=15,
                    value=int(cur_exam.duration_minutes),
                    step=15,
                )
                if st.form_submit_button("Save examination", type="primary"):
                    try:
                        updated = update_examination(
                            dataset,
                            cur_exam.model_copy(
                                update={"name": ename.strip(), "duration_minutes": int(edur)}
                            ),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Updated examination '{sel_eid}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif exam_mode == "Delete examination" and dataset.examinations:
            del_eid = st.selectbox(
                "Select examination to delete",
                [e.id for e in dataset.examinations],
                key="delete_exam_select",
            )
            cascade = st.checkbox(
                "Remove this examination from enrolled students",
                value=True,
                key="cascade_delete_exam",
            )
            confirm_del_exam = st.checkbox(
                f"Confirm deleting examination '{del_eid}'",
                key="confirm_delete_exam",
            )
            if st.button("Delete examination", disabled=not confirm_del_exam, key="btn_delete_exam"):
                try:
                    updated = delete_examination(dataset, del_eid, cascade_enrollments=cascade)
                    set_dataset(updated, dirty=True)
                    st.success(f"Deleted examination '{del_eid}'.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

    with edit_tabs[2]:
        student_mode = st.radio(
            "Student action",
            ["Add student", "Update enrollments", "Delete student"],
            horizontal=True,
            key="edit_student_mode",
        )
        section_ids = [s.id for s in dataset.sections]
        exam_ids = [e.id for e in dataset.examinations]
        if student_mode == "Add student" and section_ids:
            with st.form("form_add_student"):
                c1, c2, c3 = st.columns(3)
                sid = c1.text_input("Student ID", value=f"ST{len(dataset.students) + 1:04d}")
                sname = c2.text_input("Name", value=f"Student {len(dataset.students) + 1}")
                ssec = c3.selectbox("Section", section_ids)
                s_exams = st.multiselect("Enrolled examinations", exam_ids)
                if st.form_submit_button("Add student", type="primary"):
                    try:
                        updated = add_student(
                            dataset,
                            Student(
                                id=sid.strip(),
                                name=sname.strip(),
                                section_id=ssec,
                                exam_ids=list(s_exams),
                            ),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Added student '{sid.strip()}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif student_mode == "Update enrollments" and dataset.students:
            sel_sid = st.selectbox(
                "Select student",
                [s.id for s in dataset.students],
                key="edit_student_select",
            )
            cur_student = next(s for s in dataset.students if s.id == sel_sid)
            with st.form("form_update_student"):
                sname = st.text_input("Name", value=cur_student.name)
                s_exams = st.multiselect(
                    "Enrolled examinations",
                    exam_ids,
                    default=[eid for eid in cur_student.exam_ids if eid in exam_ids],
                )
                if st.form_submit_button("Save student", type="primary"):
                    try:
                        updated = update_student(
                            dataset,
                            cur_student.model_copy(
                                update={"name": sname.strip(), "exam_ids": list(s_exams)}
                            ),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Updated student '{sel_sid}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif student_mode == "Delete student" and dataset.students:
            del_sid = st.selectbox(
                "Select student to delete",
                [s.id for s in dataset.students],
                key="delete_student_select",
            )
            confirm_del_student = st.checkbox(
                f"Confirm deleting student '{del_sid}'",
                key="confirm_delete_student",
            )
            if st.button("Delete student", disabled=not confirm_del_student, key="btn_delete_student"):
                try:
                    updated = delete_student(dataset, del_sid)
                    set_dataset(updated, dirty=True)
                    st.success(f"Deleted student '{del_sid}'.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

    with edit_tabs[3]:
        ts_mode = st.radio(
            "Timeslot action",
            ["Add timeslot", "Delete timeslot"],
            horizontal=True,
            key="edit_ts_mode",
        )
        period_ids = [p.id for p in dataset.time_periods]
        if ts_mode == "Add timeslot" and period_ids:
            with st.form("form_add_timeslot"):
                c1, c2, c3 = st.columns(3)
                tid = c1.text_input("Timeslot ID", value=f"TS{len(dataset.timeslots) + 1:03d}")
                tdate = c2.date_input("Date")
                tpid = c3.selectbox("Time period", period_ids)
                if st.form_submit_button("Add timeslot", type="primary"):
                    try:
                        updated = add_timeslot(
                            dataset,
                            Timeslot(id=tid.strip(), date=tdate, period_id=tpid),
                        )
                        set_dataset(updated, dirty=True)
                        st.success(f"Added timeslot '{tid.strip()}'.")
                        st.rerun()
                    except (ValidationError, ValueError) as error:
                        st.error(str(error))
        elif ts_mode == "Delete timeslot" and dataset.timeslots:
            del_tid = st.selectbox(
                "Select timeslot to delete",
                [t.id for t in dataset.timeslots],
                key="delete_ts_select",
            )
            confirm_del_ts = st.checkbox(
                f"Confirm deleting timeslot '{del_tid}'",
                key="confirm_delete_ts",
            )
            if st.button("Delete timeslot", disabled=not confirm_del_ts, key="btn_delete_ts"):
                try:
                    updated = delete_timeslot(dataset, del_tid)
                    set_dataset(updated, dirty=True)
                    st.success(f"Deleted timeslot '{del_tid}'.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

st.subheader("Dataset overview", icon=":material/analytics:")
with st.container(horizontal=True):
    st.caption(f"Active dataset: **{get_dataset_name()}**")
    if is_dataset_dirty():
        st.badge("Unsaved changes", color="orange")
    else:
        st.badge("Saved / loaded", color="green")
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
