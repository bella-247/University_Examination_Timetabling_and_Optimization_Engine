import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st
from pydantic import ValidationError

from scheduler.services import DatasetService
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.state import (
    create_empty_dataset,
    get_dataset,
    get_dataset_name,
    get_dataset_revision,
    initialize_state,
    is_dataset_dirty,
    mark_dataset_saved,
    set_dataset,
)

initialize_state()

render_page_header(
    eyebrow="Workspace · Dataset",
    title="Dataset",
    description=(
        "Create, import, and export the source data used by the examination "
        "scheduler."
    ),
    help_content=(
        "Start with an empty dataset to enter records in the app, import an "
        "existing JSON file, or create demo data. Your working dataset stays "
        "in this browser session; export JSON to keep a reusable copy. "
        "Manage data opens the record editor, and Data quality checks readiness."
    ),
)

dataset = get_dataset()
replace_confirmed = True
if dataset is not None:
    st.warning(
        "Starting from scratch, importing, or generating demo data replaces the active dataset in this session. Export it first if you want to keep a copy.",
        title="Replace active dataset",
    )
    replace_confirmed = st.checkbox(
        "I understand the active dataset will be replaced",
        key=f"dataset_replace_confirm_{get_dataset_revision()}",
    )

st.subheader("Choose how to start", icon=":material/add_circle:")
start_col, import_col = st.columns(2, gap="large")
with start_col:
    with st.container(border=True):
        st.markdown("#### Start from scratch")
        st.write("Create a blank dataset, then add departments, sections, exams, rooms, and times.")
        dataset_name = st.text_input(
            "Dataset name",
            value="Untitled dataset",
            key="dataset_new_name",
        )
        if st.button(
            "Create empty dataset",
            type="primary",
            disabled=not replace_confirmed,
            icon=":material/add:",
            key="dataset_create_empty",
        ):
            create_empty_dataset(dataset_name.strip() or "Untitled dataset")
            st.rerun()
with import_col:
    with st.container(border=True):
        st.markdown("#### Import an existing dataset")
        st.write("Load a complete JSON dataset and continue working with it here.")
        uploaded_file = st.file_uploader(
            "Choose a JSON dataset file",
            type=["json"],
            help="The file must match the examination scheduler dataset schema.",
            key="dataset_upload_file",
        )
        if uploaded_file is not None:
            if st.button(
                "Validate and load dataset",
                type="primary",
                disabled=not replace_confirmed,
                key="dataset_load_upload",
            ):
                try:
                    loaded_dataset = DatasetService.load_bytes(
                        uploaded_file.getvalue(), uploaded_file.name,
                    )
                    set_dataset(loaded_dataset, name=uploaded_file.name, dirty=False)
                    st.rerun()
                except ValidationError as error:
                    st.error("Dataset schema validation failed.", title="Import failed")
                    for issue in error.errors():
                        location = ".".join(str(part) for part in issue["loc"])
                        st.write(f"- **{location or 'dataset'}**: {issue['msg']}")
                except (ValueError, TypeError) as error:
                    st.error(f"Unable to load dataset: {error}", title="Import failed")

with st.expander("Generate demo data", icon=":material/science:"):
    st.caption("Create a reproducible synthetic dataset for exploring the scheduling workflow.")
    demo_cols = st.columns(3)
    with demo_cols[0]:
        department_count = st.number_input(
            "Departments", min_value=1, max_value=10, value=2, step=1,
            key="dataset_demo_departments",
        )
        sections_per_department = st.number_input(
            "Sections per department", min_value=1, max_value=10, value=2,
            step=1, key="dataset_demo_sections_per_department",
        )
    with demo_cols[1]:
        students_per_section = st.number_input(
            "Students per section", min_value=1, max_value=200, value=10,
            step=1, key="dataset_demo_students_per_section",
        )
        examinations_per_department = st.number_input(
            "Examinations per department", min_value=1, max_value=20,
            value=2, step=1, key="dataset_demo_examinations_per_department",
        )
    with demo_cols[2]:
        room_count = st.number_input(
            "Rooms", min_value=1, max_value=50, value=3, step=1,
            key="dataset_demo_rooms",
        )
        scheduling_days = st.number_input(
            "Scheduling days", min_value=1, max_value=30, value=3, step=1,
            key="dataset_demo_scheduling_days",
        )
    seed = st.number_input(
        "Random seed", min_value=0, max_value=2_147_483_647, value=7,
        step=1, key="dataset_demo_seed",
    )
    if st.button(
        "Generate and load demo dataset",
        disabled=not replace_confirmed,
        key="dataset_generate_demo",
    ):
        try:
            demo_dataset = DatasetService.create_synthetic(
                department_count=int(department_count),
                sections_per_department=int(sections_per_department),
                students_per_section=int(students_per_section),
                examinations_per_department=int(examinations_per_department),
                room_count=int(room_count),
                scheduling_days=int(scheduling_days),
                seed=int(seed),
            )
            set_dataset(demo_dataset, name=f"demo_seed_{int(seed)}.json", dirty=True)
            st.rerun()
        except ValueError as error:
            st.error(f"Unable to generate dataset: {error}", title="Generation failed")

dataset = get_dataset()
if dataset is None:
    st.info(
        "Create an empty dataset, import a JSON file, or generate demo data to get started.",
        title="No active dataset",
    )
    st.stop()

st.subheader("Your active dataset", icon=":material/database:")
with st.container(horizontal=True):
    st.caption(f"**{get_dataset_name()}**")
    if is_dataset_dirty():
        st.badge("Unsaved in this session", color="orange")
    else:
        st.badge("Exported or imported", color="green")
summary = DatasetService.summarize(dataset)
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

st.subheader("Next steps")
next_col, quality_col = st.columns(2, gap="large")
with next_col:
    with st.container(border=True):
        st.markdown("#### Manage records")
        st.write("Add or update departments, sections, students, examinations, rooms, and scheduling times.")
        st.page_link(
            "pages/1_Dataset_Manage.py",
            label="Open data manager",
            icon=":material/edit_note:",
        )
with quality_col:
    with st.container(border=True):
        st.markdown("#### Check data quality")
        st.write("Review validation issues, capacity, and derived section and cohort details.")
        st.page_link(
            "pages/1_Dataset_Quality.py",
            label="Review data quality",
            icon=":material/task_alt:",
        )

st.subheader("Export for future use", icon=":material/download:")
st.caption("The active dataset is held in this browser session. Download JSON to keep a reusable copy.")
export_stem = Path(get_dataset_name()).stem.strip() or "dataset"
export_name = f"{export_stem}.json"
st.download_button(
    "Download dataset JSON",
    data=dataset.model_dump_json(indent=2).encode("utf-8"),
    file_name=export_name,
    mime="application/json",
    on_click=mark_dataset_saved,
    args=(export_name,),
    type="primary",
    key="dataset_download_json",
)
