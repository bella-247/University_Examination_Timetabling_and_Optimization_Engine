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
    set_dataset(updated, dirty=True, track_undo=True)


def _commit_change(
    dataset: Dataset,
    mutation: Callable[[], Dataset],
) -> None:
    try:
        updated = mutation()
    except (ValidationError, ValueError) as error:
        st.error(str(error), icon=":material/error:")
        return
    set_dataset(updated, dirty=True, track_undo=True)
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

