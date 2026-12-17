import streamlit as st


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Exam Scheduler",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Mock data
# --------------------------------------------------

dashboard_data = {
    "total_exams": 120,
    "total_students": 850,
    "total_rooms": 25,
    "scheduled_exams": 0,
    "recent_activity": [],
}


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

st.title("🎓 Examination Scheduler")
st.caption("University Examination Timetabling and Optimization System")

st.divider()

# Overview metrics
st.subheader("System Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Exams", dashboard_data["total_exams"])
col2.metric("Total Students", dashboard_data["total_students"])
col3.metric("Available Rooms", dashboard_data["total_rooms"])
col4.metric("Scheduled Exams", dashboard_data["scheduled_exams"])

st.divider()

# Scheduling progress
st.subheader("Scheduling Progress")

total_exams = dashboard_data["total_exams"]
scheduled_exams = dashboard_data["scheduled_exams"]

progress = (
    scheduled_exams / total_exams
    if total_exams > 0
    else 0
)

st.progress(progress)
st.caption(
    f"{scheduled_exams} of {total_exams} examinations scheduled "
    f"({progress:.0%})"
)

st.divider()

# Activity and system status
left_col, right_col = st.columns(2)

with left_col:
    st.subheader("Recent Activity")

    if dashboard_data["recent_activity"]:
        for activity in dashboard_data["recent_activity"]:
            st.write(f"• {activity}")
    else:
        st.info("No activity yet. Your scheduling history will appear here.")

with right_col:
    st.subheader("System Status")

    st.info(
        "No timetable has been generated yet. "
        "Start by preparing and validating an examination dataset."
    )
