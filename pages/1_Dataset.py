import json

import pandas as pd
import streamlit as st


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.title("Dataset")
st.caption(
    "Manage the academic data required by the examination scheduling engine."
)

st.divider()


# ==================================================
# MOCK DATA
# Temporary demonstration data.
# Will later be replaced by the actual data service.
# ==================================================

students = pd.DataFrame(
    [
        {"Student ID": "ST001", "Name": "Student 001", "Exams": 4},
        {"Student ID": "ST002", "Name": "Student 002", "Exams": 3},
        {"Student ID": "ST003", "Name": "Student 003", "Exams": 5},
        {"Student ID": "ST004", "Name": "Student 004", "Exams": 2},
        {"Student ID": "ST005", "Name": "Student 005", "Exams": 4},
    ]
)

exams = pd.DataFrame(
    [
        {
            "Exam ID": "EX001",
            "Exam Name": "Data Structures",
            "Duration": 120,
            "Students": 180,
        },
        {
            "Exam ID": "EX002",
            "Exam Name": "Database Systems",
            "Duration": 120,
            "Students": 150,
        },
        {
            "Exam ID": "EX003",
            "Exam Name": "Operating Systems",
            "Duration": 90,
            "Students": 120,
        },
        {
            "Exam ID": "EX004",
            "Exam Name": "Computer Networks",
            "Duration": 120,
            "Students": 140,
        },
        {
            "Exam ID": "EX005",
            "Exam Name": "Software Engineering",
            "Duration": 90,
            "Students": 160,
        },
    ]
)

rooms = pd.DataFrame(
    [
        {"Room ID": "R001", "Room Name": "Hall A", "Capacity": 200},
        {"Room ID": "R002", "Room Name": "Hall B", "Capacity": 150},
        {"Room ID": "R003", "Room Name": "Lab A", "Capacity": 80},
        {"Room ID": "R004", "Room Name": "Room 101", "Capacity": 60},
        {"Room ID": "R005", "Room Name": "Room 102", "Capacity": 50},
    ]
)

timeslots = pd.DataFrame(
    [
        {
            "Timeslot ID": "TS001",
            "Date": "2026-12-20",
            "Start": "08:00",
            "End": "10:00",
        },
        {
            "Timeslot ID": "TS002",
            "Date": "2026-12-20",
            "Start": "10:30",
            "End": "12:30",
        },
        {
            "Timeslot ID": "TS003",
            "Date": "2026-12-21",
            "Start": "08:00",
            "End": "10:00",
        },
        {
            "Timeslot ID": "TS004",
            "Date": "2026-12-21",
            "Start": "10:30",
            "End": "12:30",
        },
        {
            "Timeslot ID": "TS005",
            "Date": "2026-12-22",
            "Start": "08:00",
            "End": "10:00",
        },
    ]
)

datasets = {
    "Students": students,
    "Examinations": exams,
    "Rooms": rooms,
    "Timeslots": timeslots,
}


# ==================================================
# DATASET OVERVIEW
# ==================================================

st.subheader("Dataset Overview")

st.caption(
    "Summary of the academic resources currently available."
)

metric_columns = st.columns(4)

dataset_metrics = [
    ("Students", len(students)),
    ("Examinations", len(exams)),
    ("Rooms", len(rooms)),
    ("Timeslots", len(timeslots)),
]

for column, (label, value) in zip(metric_columns, dataset_metrics):
    with column:
        with st.container(border=True):
            st.metric(label, value)

st.write("")


# ==================================================
# DATASET CONTENTS
# ==================================================

st.subheader("Dataset Contents")

st.caption(
    "Explore the records associated with each resource."
)

selected_dataset = st.segmented_control(
    "Select resource",
    options=list(datasets.keys()),
    default="Students",
    key="selected_dataset",
)

if selected_dataset:
    selected_data = datasets[selected_dataset]

    with st.container(border=True):
        header_col, count_col = st.columns([3, 1])

        with header_col:
            st.markdown(f"**{selected_dataset}**")
            st.caption(
                f"Showing demonstration records for {selected_dataset.lower()}."
            )

        with count_col:
            st.metric("Records", len(selected_data))

        st.dataframe(
            selected_data,
            use_container_width=True,
            hide_index=True,
        )


st.write("")


# ==================================================
# DATA IMPORT
# ==================================================

st.subheader("Import Dataset")

st.caption(
    "Upload a CSV or JSON file to preview its contents."
)

resource_col, upload_col = st.columns([1, 2], gap="large")

with resource_col:
    resource_type = st.selectbox(
        "Resource type",
        options=[
            "Students",
            "Examinations",
            "Rooms",
            "Timeslots",
        ],
    )

with upload_col:
    uploaded_file = st.file_uploader(
        "Choose a dataset file",
        type=["csv", "json"],
        help="Supported formats: CSV and JSON.",
    )

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith(".csv"):
            uploaded_data = pd.read_csv(uploaded_file)

        else:
            raw_data = json.load(uploaded_file)

            if isinstance(raw_data, list):
                uploaded_data = pd.DataFrame(raw_data)
            elif isinstance(raw_data, dict):
                uploaded_data = pd.DataFrame(raw_data)
            else:
                raise ValueError(
                    "JSON must contain an object or an array of objects."
                )

        st.write("")

        st.success(
            f"File uploaded successfully: {uploaded_file.name}"
        )

        st.markdown("**File Preview**")

        preview_col1, preview_col2 = st.columns(2)

        with preview_col1:
            st.metric("Rows", len(uploaded_data))

        with preview_col2:
            st.metric("Columns", len(uploaded_data.columns))

        st.dataframe(
            uploaded_data.head(10),
            use_container_width=True,
            hide_index=True,
        )

        st.info(
            "Preview only: dataset validation, importing, and persistence "
            "will be connected to the data service in a later step."
        )

    except (ValueError, TypeError, json.JSONDecodeError, pd.errors.ParserError) as error:
        st.error(f"Unable to read the uploaded file: {error}")


# ==================================================
# PAGE FOOTER
# ==================================================

st.divider()

st.caption(
    "Examination Scheduler · Dataset Management · Demonstration Data"
)
