
import pandas as pd
import streamlit as st


# ==================================================
# PAGE HEADER
# ==================================================

st.title("Scheduling Results")
st.caption(
    "Inspect generated examination timetables, resource assignments, "
    "and scheduling outcomes."
)

st.divider()


# ==================================================
# MOCK SCHEDULING RESULTS
# Temporary demonstration data.
# ==================================================

schedule = pd.DataFrame(
    [
        {
            "Exam ID": "EX001",
            "Examination": "Data Structures",
            "Date": "2026-12-20",
            "Start": "08:00",
            "End": "10:00",
            "Room": "Hall A",
            "Students": 180,
            "Status": "Scheduled",
        },
        {
            "Exam ID": "EX002",
            "Examination": "Database Systems",
            "Date": "2026-12-20",
            "Start": "10:30",
            "End": "12:30",
            "Room": "Hall B",
            "Students": 150,
            "Status": "Scheduled",
        },
        {
            "Exam ID": "EX003",
            "Examination": "Operating Systems",
            "Date": "2026-12-21",
            "Start": "08:00",
            "End": "09:30",
            "Room": "Hall A",
            "Students": 120,
            "Status": "Scheduled",
        },
        {
            "Exam ID": "EX004",
            "Examination": "Computer Networks",
            "Date": "2026-12-21",
            "Start": "10:30",
            "End": "12:30",
            "Room": "Hall B",
            "Students": 140,
            "Status": "Scheduled",
        },
        {
            "Exam ID": "EX005",
            "Examination": "Software Engineering",
            "Date": "2026-12-22",
            "Start": "08:00",
            "End": "09:30",
            "Room": "Hall A",
            "Students": 160,
            "Status": "Scheduled",
        },
    ]
)


# ==================================================
# RESULT SUMMARY
# ==================================================

st.subheader("Scheduling Overview")

total_exams = 120
scheduled_exams = 5
unscheduled_exams = total_exams - scheduled_exams
completion = scheduled_exams / total_exams

metrics = [
    ("Total Exams", total_exams),
    ("Scheduled", scheduled_exams),
    ("Unscheduled", unscheduled_exams),
    ("Completion", f"{completion:.1%}"),
]

columns = st.columns(4)

for column, (label, value) in zip(columns, metrics):
    with column:
        with st.container(border=True):
            st.metric(label, value)


st.write("")


# ==================================================
# SCHEDULE STATUS
# ==================================================

st.subheader("Schedule Status")

with st.container(border=True):

    progress_col, status_col = st.columns([3, 1])

    with progress_col:
        st.markdown("**Scheduling completion**")
        st.progress(completion)
        st.caption(
            f"{scheduled_exams} of {total_exams} examinations scheduled."
        )

    with status_col:
        st.metric("Unscheduled", unscheduled_exams)

st.write("")


# ==================================================
# FILTERS
# ==================================================

st.subheader("Examination Timetable")

filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    selected_date = st.selectbox(
        "Filter by date",
        options=["All dates"] + sorted(schedule["Date"].unique().tolist()),
    )

with filter_col2:
    selected_room = st.selectbox(
        "Filter by room",
        options=["All rooms"] + sorted(schedule["Room"].unique().tolist()),
    )

filtered_schedule = schedule.copy()

if selected_date != "All dates":
    filtered_schedule = filtered_schedule[
        filtered_schedule["Date"] == selected_date
    ]

if selected_room != "All rooms":
    filtered_schedule = filtered_schedule[
        filtered_schedule["Room"] == selected_room
    ]

with st.container(border=True):

    st.caption(
        f"Displaying {len(filtered_schedule)} timetable records."
    )

    st.dataframe(
        filtered_schedule,
        use_container_width=True,
        hide_index=True,
    )


st.write("")


# ==================================================
# CONSTRAINT VALIDATION
# ==================================================

st.subheader("Constraint Validation")

st.caption(
    "Overview of hard-constraint validation for the generated timetable."
)

with st.container(border=True):

    validation_col1, validation_col2, validation_col3 = st.columns(3)

    with validation_col1:
        st.metric("Student Conflicts", 0)

    with validation_col2:
        st.metric("Room Conflicts", 0)

    with validation_col3:
        st.metric("Capacity Violations", 0)

    st.success(
        "No hard-constraint violations detected in the demonstration records."
    )


st.write("")


# ==================================================
# EXPORT
# ==================================================

st.subheader("Export Timetable")

st.caption(
    "Download the currently displayed timetable."
)

csv_data = filtered_schedule.to_csv(index=False).encode("utf-8")

with st.container(border=True):

    st.write(
        "Export the filtered examination timetable as a CSV file."
    )

    st.download_button(
        label="Download Timetable CSV",
        data=csv_data,
        file_name="examination_timetable.csv",
        mime="text/csv",
        icon=":material/download:",
    )


# ==================================================
# PAGE FOOTER
# ==================================================

st.divider()

st.caption("Examination Scheduler · Scheduling Results · Demonstration Data")
