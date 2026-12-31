from __future__ import annotations

import hashlib
from datetime import date, time
from typing import Callable

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    DateTimeInterval,
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)
from scheduler.services.dataset_editor import (
    add_department,
    add_examination,
    add_room,
    add_section,
    add_student,
    add_time_period,
    add_timeslot,
    delete_department,
    delete_examination,
    delete_room,
    delete_section,
    delete_student,
    delete_time_period,
    delete_timeslot,
    update_department,
    update_examination,
    update_room,
    update_section,
    update_student,
    update_time_period,
    update_timeslot,
)
from scheduler.ui.state import get_dataset_revision, set_dataset


_RESOURCE_NAMES = (
    "Departments",
    "Sections",
    "Students",
    "Examinations",
    "Rooms",
    "Time periods",
    "Timeslots",
)


def _table_data(dataset: Dataset) -> dict[str, pd.DataFrame]:
    departments = {item.id: item for item in dataset.departments}
    sections = {item.id: item for item in dataset.sections}
    examinations = {item.id: item for item in dataset.examinations}
    periods = {item.id: item for item in dataset.time_periods}
    return {
        "Departments": pd.DataFrame(
            [
                {
                    "Department ID": item.id,
                    "Department": item.name,
                    "Sections": sum(
                        section.department_id == item.id
                        for section in dataset.sections
                    ),
                    "Examinations": sum(
                        exam.department_id == item.id
                        for exam in dataset.examinations
                    ),
                }
                for item in dataset.departments
            ],
            columns=["Department ID", "Department", "Sections", "Examinations"],
        ),
        "Sections": pd.DataFrame(
            [
                {
                    "Section ID": item.id,
                    "Section": item.name,
                    "Department": departments.get(item.department_id).name
                    if item.department_id in departments
                    else item.department_id,
                    "Academic year": item.academic_year,
                    "Students": sum(
                        student.section_id == item.id
                        for student in dataset.students
                    ),
                }
                for item in dataset.sections
            ],
            columns=["Section ID", "Section", "Department", "Academic year", "Students"],
        ),
        "Students": pd.DataFrame(
            [
                {
                    "Student ID": item.id,
                    "Student": item.name,
                    "Section": sections.get(item.section_id).name
                    if item.section_id in sections
                    else item.section_id,
                    "Examinations": len(item.exam_ids),
                    "Exam IDs": ", ".join(item.exam_ids),
                }
                for item in dataset.students
            ],
            columns=["Student ID", "Student", "Section", "Examinations", "Exam IDs"],
        ),
        "Examinations": pd.DataFrame(
            [
                {
                    "Exam ID": item.id,
                    "Examination": item.name,
                    "Department": departments.get(item.department_id).name
                    if item.department_id in departments
                    else item.department_id,
                    "Year": item.academic_year,
                    "Duration": f"{item.duration_minutes} min",
                    "Enrolled students": sum(
                        item.id in student.exam_ids
                        for student in dataset.students
                    ),
                    "Eligible timeslots": "Any"
                    if item.eligible_timeslot_ids is None
                    else ", ".join(item.eligible_timeslot_ids) or "None",
                }
                for item in dataset.examinations
            ],
            columns=[
                "Exam ID", "Examination", "Department", "Year", "Duration",
                "Enrolled students", "Eligible timeslots",
            ],
        ),
        "Rooms": pd.DataFrame(
            [
                {
                    "Room ID": item.id,
                    "Room": item.name,
                    "Physical capacity": item.physical_capacity,
                    "Availability": "Unrestricted"
                    if item.available_intervals is None
                    else f"{len(item.available_intervals)} interval(s)",
                }
                for item in dataset.rooms
            ],
            columns=["Room ID", "Room", "Physical capacity", "Availability"],
        ),
        "Time periods": pd.DataFrame(
            [
                {
                    "Period ID": item.id,
                    "Period": item.name,
                    "Start": item.start_time.strftime("%H:%M"),
                    "End": item.end_time.strftime("%H:%M"),
                    "Timeslots": sum(
                        slot.period_id == item.id for slot in dataset.timeslots
                    ),
                }
                for item in dataset.time_periods
            ],
            columns=["Period ID", "Period", "Start", "End", "Timeslots"],
        ),
        "Timeslots": pd.DataFrame(
            [
                {
                    "Timeslot ID": item.id,
                    "Date": item.date.isoformat(),
                    "Time period": periods.get(item.period_id).name
                    if item.period_id in periods
                    else item.period_id,
                    "Start": periods[item.period_id].start_time.strftime("%H:%M")
                    if item.period_id in periods
                    else "",
                    "End": periods[item.period_id].end_time.strftime("%H:%M")
                    if item.period_id in periods
                    else "",
                }
                for item in dataset.timeslots
            ],
            columns=["Timeslot ID", "Date", "Time period", "Start", "End"],
        ),
    }


def _editable_table(
    dataset: Dataset,
    resource: str,
) -> tuple[pd.DataFrame, list[str], dict[str, object]]:
    departments = {item.id: item for item in dataset.departments}
    sections = {item.id: item for item in dataset.sections}
    exams = {item.id: item for item in dataset.examinations}
    periods = {item.id: item for item in dataset.time_periods}
    department_labels = {
        item.id: f"{item.name} · {item.id}"
        for item in dataset.departments
    }
    section_labels = {
        item.id: f"{item.name} · {item.id}"
        for item in dataset.sections
    }
    exam_labels = {
        item.id: f"{item.name} · {item.id}"
        for item in dataset.examinations
    }
    period_labels = {
        item.id: f"{item.name} · {item.id}"
        for item in dataset.time_periods
    }
    configs: dict[str, object] = {}

    if resource == "Departments":
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Department name": item.name,
                    "Sections": sum(section.department_id == item.id for section in dataset.sections),
                    "Examinations": sum(exam.department_id == item.id for exam in dataset.examinations),
                }
                for item in dataset.departments
            ],
            columns=["ID", "Department name", "Sections", "Examinations"],
        )
        disabled = ["ID", "Sections", "Examinations"]
    elif resource == "Sections":
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Section name": item.name,
                    "Department ID": item.department_id,
                    "Academic year": item.academic_year,
                    "Students": sum(student.section_id == item.id for student in dataset.students),
                }
                for item in dataset.sections
            ],
            columns=["ID", "Section name", "Department ID", "Academic year", "Students"],
        )
        disabled = ["ID", "Students"]
        configs["Department ID"] = st.column_config.SelectboxColumn(
            "Department ID",
            options=list(departments),
            format_func=lambda value: department_labels.get(value, value),
            required=True,
        )
    elif resource == "Students":
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Student name": item.name,
                    "Section ID": item.section_id,
                    "Exam IDs": list(item.exam_ids),
                }
                for item in dataset.students
            ],
            columns=["ID", "Student name", "Section ID", "Exam IDs"],
        )
        disabled = ["ID"]
        configs["Section ID"] = st.column_config.SelectboxColumn(
            "Section ID",
            options=list(sections),
            format_func=lambda value: section_labels.get(value, value),
            required=True,
        )
        configs["Exam IDs"] = st.column_config.MultiselectColumn(
            "Exam IDs",
            options=list(exams),
            format_func=lambda value: exam_labels.get(value, value),
            accept_new_options=False,
        )
    elif resource == "Examinations":
        exam_rows = []
        for item in dataset.examinations:
            if item.eligible_timeslot_ids is None:
                scope = "Any timeslot"
            elif item.eligible_timeslot_ids:
                scope = "Selected timeslots"
            else:
                scope = "No timeslots"
            exam_rows.append(
                {
                    "ID": item.id,
                    "Examination name": item.name,
                    "Department ID": item.department_id,
                    "Academic year": item.academic_year,
                    "Duration (min)": item.duration_minutes,
                    "Timeslot scope": scope,
                    "Eligible timeslot IDs": list(item.eligible_timeslot_ids or []),
                }
            )
        frame = pd.DataFrame(
            exam_rows,
            columns=[
                "ID", "Examination name", "Department ID", "Academic year",
                "Duration (min)", "Timeslot scope", "Eligible timeslot IDs",
            ],
        )
        disabled = ["ID"]
        configs["Department ID"] = st.column_config.SelectboxColumn(
            "Department ID",
            options=list(departments),
            format_func=lambda value: department_labels.get(value, value),
            required=True,
        )
        configs["Timeslot scope"] = st.column_config.SelectboxColumn(
            "Timeslot scope",
            options=["Any timeslot", "Selected timeslots", "No timeslots"],
            required=True,
        )
        configs["Eligible timeslot IDs"] = st.column_config.MultiselectColumn(
            "Eligible timeslot IDs",
            options=[slot.id for slot in dataset.timeslots],
            format_func=lambda value: (
                f"{next((slot.date.isoformat() for slot in dataset.timeslots if slot.id == value), '')} · {value}"
            ),
            accept_new_options=False,
        )
    elif resource == "Rooms":
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Room name": item.name,
                    "Physical capacity": item.physical_capacity,
                    "Availability": "Unrestricted"
                    if item.available_intervals is None
                    else f"{len(item.available_intervals)} interval(s)",
                }
                for item in dataset.rooms
            ],
            columns=["ID", "Room name", "Physical capacity", "Availability"],
        )
        disabled = ["ID", "Availability"]
    elif resource == "Time periods":
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Period name": item.name,
                    "Start": item.start_time,
                    "End": item.end_time,
                    "Timeslots": sum(slot.period_id == item.id for slot in dataset.timeslots),
                }
                for item in dataset.time_periods
            ],
            columns=["ID", "Period name", "Start", "End", "Timeslots"],
        )
        disabled = ["ID", "Timeslots"]
        configs["Start"] = st.column_config.TimeColumn("Start", format="HH:mm")
        configs["End"] = st.column_config.TimeColumn("End", format="HH:mm")
    else:
        frame = pd.DataFrame(
            [
                {
                    "ID": item.id,
                    "Date": item.date,
                    "Period ID": item.period_id,
                    "Period": periods[item.period_id].name if item.period_id in periods else item.period_id,
                }
                for item in dataset.timeslots
            ],
            columns=["ID", "Date", "Period ID", "Period"],
        )
        disabled = ["ID", "Period"]
        configs["Date"] = st.column_config.DateColumn("Date", format="YYYY-MM-DD")
        configs["Period ID"] = st.column_config.SelectboxColumn(
            "Period ID",
            options=list(periods),
            format_func=lambda value: period_labels.get(value, value),
            required=True,
        )

    row_ids = [str(value) for value in frame["ID"].tolist()]
    return frame, row_ids, {"disabled": disabled, "column_config": configs}


def _as_date(value: object) -> date:
    if isinstance(value, date) and not isinstance(value, pd.Timestamp):
        return value
    return pd.Timestamp(value).date()


def _as_time(value: object) -> time:
    if isinstance(value, time):
        return value
    return time.fromisoformat(str(value))


def _update_inline_record(
    dataset: Dataset,
    resource: str,
    record_id: str,
    changes: dict[str, object],
) -> Dataset:
    if resource == "Departments":
        current = next(item for item in dataset.departments if item.id == record_id)
        return update_department(
            dataset,
            Department(
                id=current.id,
                name=str(changes.get("Department name", current.name)),
            ),
        )
    if resource == "Sections":
        current = next(item for item in dataset.sections if item.id == record_id)
        return update_section(
            dataset,
            Section(
                id=current.id,
                name=str(changes.get("Section name", current.name)),
                department_id=str(changes.get("Department ID", current.department_id)),
                academic_year=int(changes.get("Academic year", current.academic_year)),
            ),
        )
    if resource == "Students":
        current = next(item for item in dataset.students if item.id == record_id)
        return update_student(
            dataset,
            Student(
                id=current.id,
                name=str(changes.get("Student name", current.name)),
                section_id=str(changes.get("Section ID", current.section_id)),
                exam_ids=list(changes.get("Exam IDs", current.exam_ids)),
            ),
        )
    if resource == "Examinations":
        current = next(item for item in dataset.examinations if item.id == record_id)
        if current.eligible_timeslot_ids is None:
            current_scope = "Any timeslot"
        elif current.eligible_timeslot_ids:
            current_scope = "Selected timeslots"
        else:
            current_scope = "No timeslots"
        scope = str(changes.get("Timeslot scope", current_scope))
        if scope == "Any timeslot":
            eligible: list[str] | None = None
        elif scope == "No timeslots":
            eligible = []
        else:
            eligible = list(
                changes.get("Eligible timeslot IDs", current.eligible_timeslot_ids or [])
            )
        return update_examination(
            dataset,
            Examination(
                id=current.id,
                name=str(changes.get("Examination name", current.name)),
                department_id=str(changes.get("Department ID", current.department_id)),
                academic_year=int(changes.get("Academic year", current.academic_year)),
                duration_minutes=int(changes.get("Duration (min)", current.duration_minutes)),
                eligible_timeslot_ids=eligible,
            ),
        )
    if resource == "Rooms":
        current = next(item for item in dataset.rooms if item.id == record_id)
        return update_room(
            dataset,
            Room(
                id=current.id,
                name=str(changes.get("Room name", current.name)),
                physical_capacity=int(changes.get("Physical capacity", current.physical_capacity)),
                available_intervals=current.available_intervals,
            ),
        )
    if resource == "Time periods":
        current = next(item for item in dataset.time_periods if item.id == record_id)
        return update_time_period(
            dataset,
            TimePeriod(
                id=current.id,
                name=str(changes.get("Period name", current.name)),
                start_time=_as_time(changes.get("Start", current.start_time)),
                end_time=_as_time(changes.get("End", current.end_time)),
            ),
        )
    current = next(item for item in dataset.timeslots if item.id == record_id)
    return update_timeslot(
        dataset,
        Timeslot(
            id=current.id,
            date=_as_date(changes.get("Date", current.date)),
            period_id=str(changes.get("Period ID", current.period_id)),
        ),
    )


def _save_inline_edit(
    resource: str,
    editor_key: str,
    row_ids: tuple[str, ...],
) -> None:
    widget_state = st.session_state.get(editor_key, {})
    edits = widget_state.get("edited_rows", {})
    dataset = st.session_state.get("dataset")
    if dataset is None or not edits:
        return
    updated = dataset
    try:
        for row_index, changes in edits.items():
            record_id = row_ids[int(row_index)]
            updated = _update_inline_record(
                updated, resource, record_id, dict(changes),
            )
    except (IndexError, KeyError, TypeError, ValueError, ValidationError) as error:
        st.session_state["manager_inline_edit_error"] = str(error)
        st.session_state.pop(editor_key, None)
        return
    set_dataset(updated, dirty=True)


def _commit_change(
    dataset: Dataset,
    mutation: Callable[[], Dataset],
) -> None:
    try:
        updated = mutation()
    except (ValidationError, ValueError) as error:
        st.error(str(error), icon=":material/error:")
        return
    set_dataset(updated, dirty=True)
    st.rerun()


def _delete_form(
    *,
    label: str,
    options: list[str],
    key: str,
    delete: Callable[[str], Dataset],
    dataset: Dataset,
) -> None:
    if not options:
        st.info(f"There are no {label.lower()} to remove yet.")
        return
    selected = st.selectbox(f"Select {label.lower()}", options, key=f"{key}_record")
    st.caption("Dependent records are protected. Resolve them first if removal is blocked.")
    confirmed = st.checkbox(
        f"I understand this will remove {selected}.",
        key=f"{key}_confirm_{selected}",
    )
    if st.button(
        f"Delete {label.lower()}",
        type="primary",
        disabled=not confirmed,
        key=f"{key}_submit",
    ):
        _commit_change(dataset, lambda: delete(selected))


def _department_editor(dataset: Dataset, action: str) -> None:
    records = dataset.departments
    if action == "Add":
        with st.form("manager_department_add"):
            c1, c2 = st.columns(2)
            record_id = c1.text_input("Department ID", key="manager_department_new_id")
            name = c2.text_input("Department name", key="manager_department_new_name")
            if st.form_submit_button("Add department", type="primary"):
                _commit_change(
                    dataset,
                    lambda: add_department(
                        dataset,
                        Department(id=record_id, name=name),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a department before editing one.")
            return
        selected = st.selectbox(
            "Choose a department", [item.id for item in records],
            key="manager_department_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_department_update"):
            name = st.text_input(
                "Department name", value=current.name,
                key=f"manager_department_name_{current.id}",
            )
            if st.form_submit_button("Save department", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_department(
                        dataset,
                        Department(id=current.id, name=name),
                    ),
                )
    else:
        _delete_form(
            label="department", options=[item.id for item in records],
            key="manager_department_delete", delete=lambda item_id: delete_department(dataset, item_id),
            dataset=dataset,
        )


def _section_editor(dataset: Dataset, action: str) -> None:
    records = dataset.sections
    department_ids = [item.id for item in dataset.departments]
    if action == "Add":
        if not department_ids:
            st.info("Add a department first so each section has an owner.")
            return
        with st.form("manager_section_add"):
            c1, c2 = st.columns(2)
            record_id = c1.text_input("Section ID", key="manager_section_new_id")
            name = c2.text_input("Section name", key="manager_section_new_name")
            c3, c4 = st.columns(2)
            department_id = c3.selectbox("Department", department_ids)
            year = c4.number_input("Academic year", min_value=1, value=1, step=1)
            if st.form_submit_button("Add section", type="primary"):
                _commit_change(
                    dataset,
                    lambda: add_section(
                        dataset,
                        Section(
                            id=record_id, name=name, department_id=department_id,
                            academic_year=int(year),
                        ),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a section before editing one.")
            return
        selected = st.selectbox(
            "Choose a section", [item.id for item in records],
            key="manager_section_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_section_update"):
            c1, c2 = st.columns(2)
            name = c1.text_input(
                "Section name", value=current.name,
                key=f"manager_section_name_{current.id}",
            )
            department_id = c2.selectbox(
                "Department", department_ids,
                index=department_ids.index(current.department_id),
                key=f"manager_section_department_{current.id}",
            )
            year = st.number_input(
                "Academic year", min_value=1, value=current.academic_year, step=1,
                key=f"manager_section_year_{current.id}",
            )
            if st.form_submit_button("Save section", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_section(
                        dataset,
                        Section(
                            id=current.id,
                            name=name,
                            department_id=department_id,
                            academic_year=int(year),
                        ),
                    ),
                )
    else:
        _delete_form(
            label="section", options=[item.id for item in records],
            key="manager_section_delete", delete=lambda item_id: delete_section(dataset, item_id),
            dataset=dataset,
        )


def _student_editor(dataset: Dataset, action: str) -> None:
    records = dataset.students
    section_ids = [item.id for item in dataset.sections]
    exam_ids = [item.id for item in dataset.examinations]
    if action == "Add":
        if not section_ids:
            st.info("Add a section first so each student belongs to a section.")
            return
        with st.form("manager_student_add"):
            c1, c2 = st.columns(2)
            record_id = c1.text_input("Student ID", key="manager_student_new_id")
            name = c2.text_input("Student name", key="manager_student_new_name")
            section_id = st.selectbox("Section", section_ids)
            enrolled = st.multiselect("Enrolled examinations", exam_ids)
            if st.form_submit_button("Add student", type="primary"):
                _commit_change(
                    dataset,
                    lambda: add_student(
                        dataset,
                        Student(
                            id=record_id, name=name, section_id=section_id,
                            exam_ids=list(enrolled),
                        ),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a student before editing one.")
            return
        selected = st.selectbox(
            "Choose a student", [item.id for item in records],
            key="manager_student_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_student_update"):
            name = st.text_input(
                "Student name", value=current.name,
                key=f"manager_student_name_{current.id}",
            )
            section_id = st.selectbox(
                "Section", section_ids,
                index=section_ids.index(current.section_id),
                key=f"manager_student_section_{current.id}",
            )
            enrolled = st.multiselect(
                "Enrolled examinations", exam_ids,
                default=[item for item in current.exam_ids if item in exam_ids],
                key=f"manager_student_exams_{current.id}",
            )
            if st.form_submit_button("Save student", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_student(
                        dataset,
                        Student(
                            id=current.id,
                            name=name,
                            section_id=section_id,
                            exam_ids=list(enrolled),
                        ),
                    ),
                )
    else:
        _delete_form(
            label="student", options=[item.id for item in records],
            key="manager_student_delete", delete=lambda item_id: delete_student(dataset, item_id),
            dataset=dataset,
        )


def _eligible_timeslots_form(
    current: Examination | None,
    timeslot_ids: list[str],
) -> list[str] | None:
    identity = current.id if current is not None else "new"
    if current is None or current.eligible_timeslot_ids is None:
        mode = "Any timeslot"
    elif not current.eligible_timeslot_ids:
        mode = "No timeslots"
    else:
        mode = "Selected timeslots"
    selected_mode = st.selectbox(
        "Timeslot eligibility",
        ["Any timeslot", "Selected timeslots", "No timeslots"],
        index=["Any timeslot", "Selected timeslots", "No timeslots"].index(mode),
        key=f"manager_exam_eligibility_mode_{identity}",
    )
    if selected_mode == "Any timeslot":
        return None
    if selected_mode == "No timeslots":
        return []
    return st.multiselect(
        "Eligible timeslots", timeslot_ids,
        default=(
            [item for item in current.eligible_timeslot_ids if item in timeslot_ids]
            if current is not None and current.eligible_timeslot_ids is not None
            else []
        ),
        key=f"manager_exam_eligible_timeslots_{identity}",
    )


def _examination_fields(
    dataset: Dataset,
    current: Examination | None = None,
) -> tuple[str, str, int, int, list[str] | None]:
    department_ids = [item.id for item in dataset.departments]
    if not department_ids:
        st.info("Add a department first so each examination has an owner.")
        return "", "", 1, 1, None
    timeslot_ids = [item.id for item in dataset.timeslots]
    identity = current.id if current is not None else "new"
    c1, c2 = st.columns(2)
    name = c1.text_input(
        "Examination name",
        value=current.name if current else "",
        key=f"manager_exam_name_{identity}",
    )
    department_id = c2.selectbox(
        "Department", department_ids,
        index=(department_ids.index(current.department_id) if current else 0),
        key=f"manager_exam_department_{identity}",
    )
    c3, c4 = st.columns(2)
    year = c3.number_input(
        "Academic year", min_value=1,
        value=current.academic_year if current else 1, step=1,
        key=f"manager_exam_year_{identity}",
    )
    duration = c4.number_input(
        "Duration in minutes", min_value=1,
        value=current.duration_minutes if current else 120, step=15,
        key=f"manager_exam_duration_{identity}",
    )
    eligibility = _eligible_timeslots_form(current, timeslot_ids)
    return name, department_id, int(year), int(duration), eligibility


def _examination_editor(dataset: Dataset, action: str) -> None:
    records = dataset.examinations
    if action == "Add":
        with st.form("manager_exam_add"):
            record_id = st.text_input("Exam ID", key="manager_exam_new_id")
            name, department_id, year, duration, eligibility = _examination_fields(dataset)
            if st.form_submit_button("Add examination", type="primary"):
                if not department_id:
                    return
                _commit_change(
                    dataset,
                    lambda: add_examination(
                        dataset,
                        Examination(
                            id=record_id, name=name, department_id=department_id,
                            academic_year=year, duration_minutes=duration,
                            eligible_timeslot_ids=eligibility,
                        ),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add an examination before editing one.")
            return
        selected = st.selectbox(
            "Choose an examination", [item.id for item in records],
            key="manager_exam_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_exam_update"):
            name, department_id, year, duration, eligibility = _examination_fields(dataset, current)
            if st.form_submit_button("Save examination", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_examination(
                        dataset,
                        Examination(
                            id=current.id,
                            name=name,
                            department_id=department_id,
                            academic_year=year,
                            duration_minutes=duration,
                            eligible_timeslot_ids=eligibility,
                        ),
                    ),
                )
    else:
        if not records:
            st.info("There are no examinations to remove yet.")
            return
        selected = st.selectbox(
            "Select examination", [item.id for item in records],
            key="manager_exam_delete_record",
        )
        enrollment_count = sum(
            selected in student.exam_ids for student in dataset.students
        )
        cascade = False
        if enrollment_count:
            cascade = st.checkbox(
                f"Also remove this examination from {enrollment_count} student enrollment(s)",
                key=f"manager_exam_delete_cascade_{selected}",
            )
        confirmed = st.checkbox(
            f"I understand this will remove {selected}.",
            key=f"manager_exam_delete_confirm_{selected}",
        )
        if st.button(
            "Delete examination",
            type="primary",
            disabled=not confirmed or (enrollment_count > 0 and not cascade),
            key="manager_exam_delete_submit",
        ):
            _commit_change(
                dataset,
                lambda: delete_examination(
                    dataset, selected, cascade_enrollments=cascade,
                ),
            )


def _room_editor(dataset: Dataset, action: str) -> None:
    records = dataset.rooms
    if action == "Add":
        with st.form("manager_room_add"):
            c1, c2 = st.columns(2)
            record_id = c1.text_input("Room ID", key="manager_room_new_id")
            name = c2.text_input("Room name", key="manager_room_new_name")
            capacity = st.number_input("Physical capacity", min_value=1, value=40, step=1)
            availability_is_valid, availability = _room_availability_input(
                None, "manager_room_add_availability",
            )
            if st.form_submit_button("Add room", type="primary") and availability_is_valid:
                _commit_change(
                    dataset,
                    lambda: add_room(
                        dataset,
                        Room(
                            id=record_id,
                            name=name,
                            physical_capacity=int(capacity),
                            available_intervals=availability,
                        ),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a room before editing one.")
            return
        selected = st.selectbox(
            "Choose a room", [item.id for item in records],
            key="manager_room_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_room_update"):
            name = st.text_input(
                "Room name", value=current.name,
                key=f"manager_room_name_{current.id}",
            )
            capacity = st.number_input(
                "Physical capacity", min_value=1,
                value=current.physical_capacity, step=1,
                key=f"manager_room_capacity_{current.id}",
            )
            availability_is_valid, availability = _room_availability_input(
                current, "manager_room_update_availability",
            )
            if st.form_submit_button("Save room", type="primary") and availability_is_valid:
                _commit_change(
                    dataset,
                    lambda: update_room(
                        dataset,
                        Room(
                            id=current.id,
                            name=name,
                            physical_capacity=int(capacity),
                            available_intervals=availability,
                        ),
                    ),
                )
    else:
        _delete_form(
            label="room", options=[item.id for item in records],
            key="manager_room_delete", delete=lambda item_id: delete_room(dataset, item_id),
            dataset=dataset,
        )


def _room_availability_input(
    current: Room | None,
    key: str,
) -> tuple[bool, list[DateTimeInterval] | None]:
    existing = current.available_intervals if current is not None else None
    identity = current.id if current is not None else "new"
    mode = st.selectbox(
        "Room availability",
        ["Unrestricted", "Limit to date and time intervals"],
        index=1 if existing is not None else 0,
        key=f"{key}_{identity}_mode",
    )
    if mode == "Unrestricted":
        return True, None
    st.caption(
        "Add one row per available interval. Leave the table empty to mark "
        "the room unavailable throughout the scheduling horizon."
    )
    frame = pd.DataFrame(
        [
            {"Starts at": item.start_at, "Ends at": item.end_at}
            for item in existing or []
        ],
        columns=["Starts at", "Ends at"],
    )
    if frame.empty:
        frame = pd.DataFrame(
            {
                "Starts at": pd.Series(dtype="datetime64[ns]"),
                "Ends at": pd.Series(dtype="datetime64[ns]"),
            }
        )
    edited = st.data_editor(
        frame,
        num_rows="dynamic",
        hide_index=True,
        key=f"{key}_{identity}_intervals",
        column_config={
            "Starts at": st.column_config.DatetimeColumn(
                "Starts at", format="YYYY-MM-DD HH:mm", required=True,
            ),
            "Ends at": st.column_config.DatetimeColumn(
                "Ends at", format="YYYY-MM-DD HH:mm", required=True,
            ),
        },
        alt="Available start and end times for the room.",
    )
    intervals: list[DateTimeInterval] = []
    for row_number, row in enumerate(edited.to_dict(orient="records"), start=1):
        start_value = row.get("Starts at")
        end_value = row.get("Ends at")
        if pd.isna(start_value) or pd.isna(end_value):
            st.error(
                f"Availability row {row_number} needs both a start and end time."
            )
            return False, None
        try:
            intervals.append(
                DateTimeInterval(
                    start_at=pd.Timestamp(start_value).to_pydatetime(),
                    end_at=pd.Timestamp(end_value).to_pydatetime(),
                )
            )
        except ValidationError as error:
            st.error(f"Availability row {row_number}: {error}")
            return False, None
    return True, intervals


def _time_period_editor(dataset: Dataset, action: str) -> None:
    records = dataset.time_periods
    if action == "Add":
        with st.form("manager_period_add"):
            c1, c2 = st.columns(2)
            record_id = c1.text_input("Period ID", key="manager_period_new_id")
            name = c2.text_input("Period name", key="manager_period_new_name")
            c3, c4 = st.columns(2)
            start = c3.time_input("Starts at", value=time(9, 0))
            end = c4.time_input("Ends at", value=time(12, 0))
            if st.form_submit_button("Add time period", type="primary"):
                _commit_change(
                    dataset,
                    lambda: add_time_period(
                        dataset,
                        TimePeriod(id=record_id, name=name, start_time=start, end_time=end),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a time period before editing one.")
            return
        selected = st.selectbox(
            "Choose a time period", [item.id for item in records],
            key="manager_period_update_select",
        )
        current = next(item for item in records if item.id == selected)
        references = [item.id for item in dataset.timeslots if item.period_id == selected]
        if references:
            st.info(
                f"This period is used by {len(references)} timeslot(s). Update or remove those timeslots first."
            )
            return
        with st.form("manager_period_update"):
            c1, c2 = st.columns(2)
            name = c1.text_input(
                "Period name", value=current.name,
                key=f"manager_period_name_{current.id}",
            )
            start = c2.time_input(
                "Starts at", value=current.start_time,
                key=f"manager_period_start_{current.id}",
            )
            end = st.time_input(
                "Ends at", value=current.end_time,
                key=f"manager_period_end_{current.id}",
            )
            if st.form_submit_button("Save time period", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_time_period(
                        dataset,
                        TimePeriod(
                            id=current.id,
                            name=name,
                            start_time=start,
                            end_time=end,
                        ),
                    ),
                )
    else:
        _delete_form(
            label="time period", options=[item.id for item in records],
            key="manager_period_delete",
            delete=lambda item_id: delete_time_period(dataset, item_id),
            dataset=dataset,
        )


def _timeslot_editor(dataset: Dataset, action: str) -> None:
    records = dataset.timeslots
    period_ids = [item.id for item in dataset.time_periods]
    if action == "Add":
        if not period_ids:
            st.info("Add a time period first so a timeslot has a time window.")
            return
        with st.form("manager_timeslot_add"):
            c1, c2, c3 = st.columns(3)
            record_id = c1.text_input("Timeslot ID", key="manager_timeslot_new_id")
            slot_date = c2.date_input("Date", value=date.today())
            period_id = c3.selectbox("Time period", period_ids)
            if st.form_submit_button("Add timeslot", type="primary"):
                _commit_change(
                    dataset,
                    lambda: add_timeslot(
                        dataset,
                        Timeslot(id=record_id, date=slot_date, period_id=period_id),
                    ),
                )
    elif action == "Update":
        if not records:
            st.info("Add a timeslot before editing one.")
            return
        selected = st.selectbox(
            "Choose a timeslot", [item.id for item in records],
            key="manager_timeslot_update_select",
        )
        current = next(item for item in records if item.id == selected)
        with st.form("manager_timeslot_update"):
            c1, c2 = st.columns(2)
            slot_date = c1.date_input(
                "Date", value=current.date,
                key=f"manager_timeslot_date_{current.id}",
            )
            period_id = c2.selectbox(
                "Time period", period_ids,
                index=period_ids.index(current.period_id),
                key=f"manager_timeslot_period_{current.id}",
            )
            if st.form_submit_button("Save timeslot", type="primary"):
                _commit_change(
                    dataset,
                    lambda: update_timeslot(
                        dataset,
                        Timeslot(
                            id=current.id,
                            date=slot_date,
                            period_id=period_id,
                        ),
                    ),
                )
    else:
        _delete_form(
            label="timeslot", options=[item.id for item in records],
            key="manager_timeslot_delete",
            delete=lambda item_id: delete_timeslot(dataset, item_id),
            dataset=dataset,
        )


def render_dataset_manager(dataset: Dataset) -> None:
    st.subheader("Manage records", icon=":material/edit:")
    st.write(
        "Choose a record type, review what is already in the dataset, then "
        "add, update, or remove records. Start with departments and sections "
        "before adding students and examinations."
    )
    resources = _table_data(dataset)
    selected = st.selectbox(
        "Record type", _RESOURCE_NAMES, key="manager_resource",
    )
    frame = resources[selected]
    count = len(frame)
    noun = {
        "Departments": "department",
        "Sections": "section",
        "Students": "student",
        "Examinations": "examination",
        "Rooms": "room",
        "Time periods": "time period",
        "Timeslots": "timeslot",
    }[selected]
    st.caption(f"{count:,} {noun} {'record' if count == 1 else 'records'}")
    query = st.text_input(
        "Search records", key="manager_search",
        placeholder=f"Search {selected.lower()} by any field",
    )
    visible = frame
    if query.strip() and not frame.empty:
        matches = frame.astype(str).apply(
            lambda column: column.str.contains(
                query.strip(), case=False, regex=False, na=False,
            )
        ).any(axis=1)
        visible = frame.loc[matches]
        st.caption(f"{len(visible):,} matching record(s)")
    action = st.segmented_control(
        "Record action",
        ["Edit table", "Add", "Update", "Delete"],
        default="Edit table",
        key="manager_action",
    ) or "Add"
    if action == "Edit table":
        editable, row_ids, editor_options = _editable_table(dataset, selected)
        filtered_row_ids = row_ids
        if query.strip() and not editable.empty:
            matches = editable.astype(str).apply(
                lambda column: column.str.contains(
                    query.strip(), case=False, regex=False, na=False,
                )
            ).any(axis=1)
            editable = editable.loc[matches]
            filtered_row_ids = [row_ids[index] for index in editable.index]
            editable = editable.reset_index(drop=True)
        referenced_period_ids = {
            slot.period_id for slot in dataset.timeslots
        }
        if selected == "Time periods" and referenced_period_ids:
            st.info(
                "Periods referenced by timeslots cannot be edited. Update or remove their timeslots first; blocked edits are reverted."
            )
        st.caption(
            "Double-click an editable cell to change it. Valid changes save "
            "immediately to the shared dataset and are included in JSON export."
        )
        query_fingerprint = hashlib.sha1(
            query.strip().casefold().encode("utf-8")
        ).hexdigest()[:8]
        editor_key = (
            f"manager_table_{selected.lower().replace(' ', '_')}_"
            f"{get_dataset_revision()}_{query_fingerprint}"
        )
        st.data_editor(
            editable,
            width="stretch",
            height=380,
            hide_index=True,
            num_rows="fixed",
            key=editor_key,
            on_change=_save_inline_edit,
            args=(selected, editor_key, tuple(filtered_row_ids)),
            alt=f"Editable {selected.lower()} records in the active dataset.",
            **editor_options,
        )
    else:
        st.dataframe(
            visible,
            width="stretch",
            height=380,
            hide_index=True,
            alt=f"{selected} records and their relationships in the active dataset.",
        )
        with st.container(border=True):
            st.markdown(
                f"**{action} {selected[:-1].lower() if selected.endswith('s') else selected.lower()}**"
            )
            st.caption(
                "Record IDs stay fixed after creation so linked records remain connected."
            )
            editor = {
                "Departments": _department_editor,
                "Sections": _section_editor,
                "Students": _student_editor,
                "Examinations": _examination_editor,
                "Rooms": _room_editor,
                "Time periods": _time_period_editor,
                "Timeslots": _timeslot_editor,
            }[selected]
            editor(dataset, action)

    if inline_error := st.session_state.pop("manager_inline_edit_error", None):
        st.error(
            f"The edit was not saved. {inline_error}",
            title="Check this value",
        )
