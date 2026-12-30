import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.dataset_manager import render_dataset_manager
from scheduler.ui.state import (
    get_dataset,
    get_dataset_name,
    initialize_state,
    is_dataset_dirty,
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

with st.container(horizontal=True):
    st.caption(f"Active dataset: **{get_dataset_name()}**")
    if is_dataset_dirty():
        st.badge("Unsaved in this session", color="orange")
    else:
        st.badge("Exported or imported", color="green")
st.page_link("pages/1_Dataset.py", label="Dataset overview and export", icon=":material/arrow_back:")
render_dataset_manager(dataset)
