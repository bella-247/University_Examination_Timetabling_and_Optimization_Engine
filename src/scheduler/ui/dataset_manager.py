from __future__ import annotations

import hashlib
import io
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
from scheduler.services.dataset_csv import build_csv_template, import_csv_records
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



from scheduler.ui.dataset_editor.academic_editors import (
    _department_editor,
    _section_editor,
    _student_editor,
)
from scheduler.ui.dataset_editor.exam_room_editors import (
    _examination_editor,
    _room_editor,
)
from scheduler.ui.dataset_editor.time_editors import (
    _time_period_editor,
    _timeslot_editor,
)

def render_dataset_manager(dataset: Dataset) -> None:
    requested_resource = st.query_params.get("resource")
    requested_search = st.query_params.get("search")
    if requested_resource in _RESOURCE_NAMES:
        st.session_state["manager_resource"] = requested_resource
    if requested_search:
        st.session_state["manager_search"] = requested_search
    if requested_resource or requested_search:
        st.query_params.clear()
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
        ["Edit table", "Add", "Update", "Delete", "Import CSV"],
        default="Edit table",
        key="manager_action",
    ) or "Add"
    if action == "Import CSV":
        st.dataframe(
            visible,
            width="stretch",
            height=260,
            hide_index=True,
            alt=f"{selected} records before CSV import.",
        )
        st.caption(
            "Import adds records to this dataset. Every row is validated first; "
            "if any row is invalid, nothing is added."
        )
        st.download_button(
            "Download CSV template",
            data=build_csv_template(selected),
            file_name=f"{selected.lower().replace(' ', '_')}_template.csv",
            mime="text/csv",
            on_click="ignore",
            key=f"csv_template_{selected}",
        )
        uploaded = st.file_uploader(
            f"Choose a {selected.lower()} CSV",
            type=["csv"],
            key=f"csv_upload_{selected}",
        )
        if uploaded is not None:
            content = uploaded.getvalue()
            try:
                preview = pd.read_csv(
                    io.BytesIO(content),
                    dtype=str,
                    keep_default_na=False,
                )
            except (
                UnicodeDecodeError,
                pd.errors.EmptyDataError,
                pd.errors.ParserError,
            ) as error:
                st.error(f"Could not preview this CSV: {error}")
            else:
                st.caption(f"Preview · first {min(len(preview), 20)} of {len(preview)} rows")
                st.dataframe(
                    preview.head(20),
                    width="stretch",
                    hide_index=True,
                    alt=f"Preview of the uploaded {selected.lower()} CSV.",
                )
                result = import_csv_records(dataset, selected, content)
                if result.ok:
                    if st.button(
                        f"Import {result.imported_rows} record(s)",
                        type="primary",
                        key=f"csv_import_{selected}",
                    ):
                        set_dataset(result.dataset, dirty=True, track_undo=True)
                        st.session_state.pop(f"csv_upload_{selected}", None)
                        st.rerun()
                else:
                    st.error("Import blocked. Fix these issues and upload again:")
                    for error in result.errors:
                        st.write(f"- {error}")
    elif action == "Edit table":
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

