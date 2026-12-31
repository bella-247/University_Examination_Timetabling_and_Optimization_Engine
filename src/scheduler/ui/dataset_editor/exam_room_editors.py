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



from scheduler.ui.dataset_editor.shared import _commit_change, _delete_form, _editable_table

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

