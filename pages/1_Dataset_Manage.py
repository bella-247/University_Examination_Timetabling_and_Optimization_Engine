import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.dataset_manager import render_dataset_manager
from scheduler.ui.state import (
    get_dataset,
    get_dataset_name,
    get_dataset_undo_stack,
    initialize_state,
    is_dataset_dirty,
    undo_last_dataset_edit,
)

initialize_state()
render_page_header(
    eyebrow="Workspace · Dataset",
    title="Manage data",
    description=(
        "Create and maintain departments, sections, students, examinations, "
        "rooms, time periods, and timeslots."
    ),
    help_content=(
        "Select a record type, scan or search the current records, then choose "
        "Add, Update, or Delete. Create departments before sections, sections "
        "before students, and time periods before timeslots. Delete operations "
        "protect records that are still referenced elsewhere. Export your work "
        "from Dataset when you are ready to keep a reusable copy."
    ),
)

dataset = get_dataset()
if dataset is None:
    st.info("Create or import a dataset before managing records.", title="Dataset required")
    st.page_link("pages/1_Dataset.py", label="Open Dataset", icon=":material/database:")
    st.stop()

status_col, undo_col = st.columns([4, 1], vertical_alignment="center")
with status_col:
    st.caption(f"Active dataset: **{get_dataset_name()}**")
    if is_dataset_dirty():
        st.badge("Unsaved in this session", color="orange")
    else:
        st.badge("Exported or imported", color="green")
    undo_depth = len(get_dataset_undo_stack())
    st.caption(f"Undo history: {undo_depth} change(s) · most recent first")
with undo_col:
    if st.button(
        "Undo last change",
        icon=":material/undo:",
        disabled=undo_depth == 0,
        width="stretch",
        key="dataset_undo_last",
    ):
        undo_last_dataset_edit()
        st.rerun()
st.page_link("pages/1_Dataset.py", label="Dataset overview and export", icon=":material/arrow_back:")
render_dataset_manager(dataset)
