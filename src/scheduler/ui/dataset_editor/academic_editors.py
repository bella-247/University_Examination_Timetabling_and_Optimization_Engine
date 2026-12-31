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

