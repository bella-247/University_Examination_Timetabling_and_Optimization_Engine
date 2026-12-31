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

