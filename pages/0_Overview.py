from datetime import datetime
import streamlit as st


st.title("🎓 Examination Scheduler")
st.caption("University examination timetabling and optimization system")

st.divider()

# --------------------------------------------------
# System overview
# --------------------------------------------------

st.subheader("System Overview")

metrics = [
    ("Total Exams", "120", "Examinations in dataset"),
    ("Students", "850", "Registered students"),
    ("Available Rooms", "25", "Rooms in the system"),
    ("Scheduled Exams", "0", "Successfully scheduled"),
]

columns = st.columns(4)

for column, (label, value, description) in zip(columns, metrics):
    with column:
        with st.container(border=True):
            st.metric(label=label, value=value)
            st.caption(description)

st.write("")

# --------------------------------------------------
# Scheduling progress
# --------------------------------------------------

st.subheader("Scheduling Progress")

with st.container(border=True):
    progress_col, percentage_col = st.columns([4, 1])

    with progress_col:
        st.markdown("**Examination scheduling**")
        st.progress(0.0)
        st.caption("No examinations have been scheduled yet.")

    with percentage_col:
        st.metric("Completion", "0%")

st.write("")

# --------------------------------------------------
# Activity and system status
# --------------------------------------------------

st.subheader("System Activity")

activity_col, status_col = st.columns(2, gap="large")

with activity_col:
    with st.container(border=True):
        st.markdown("**Recent Activity**")
        st.caption("Latest operations performed by the system.")

        st.write("")

        st.info(
            "No recent activity. Your scheduling history "
            "will appear here once you start working."
        )

with status_col:
    with st.container(border=True):
        st.markdown("**System Status**")
        st.caption("Current system readiness.")

        st.write("")

        status_items = [
            ("Dataset", "Not loaded"),
            ("Configuration", "Not configured"),
            ("Scheduling Engine", "Ready"),
            ("Results", "Not available"),
        ]

        for label, status in status_items:
            left, right = st.columns([2, 1])

            with left:
                st.write(label)

            with right:
                st.caption(status)

st.write("")

# --------------------------------------------------
# Getting started
# --------------------------------------------------

st.subheader("Get Started")

with st.container(border=True):
    st.markdown("### Prepare your examination dataset")

    st.write(
        "Start by loading your students, examinations, rooms, "
        "and available timeslots. You can then configure and "
        "run the scheduling algorithms."
    )

    st.page_link(
        "pages/1_Dataset.py",
        label="Go to Dataset",
        icon=":material/database:",
    )

st.write("")

st.caption(
    f"Examination Scheduler · Overview · "
    f"{datetime.now().strftime('%d %b %Y')}"
)
