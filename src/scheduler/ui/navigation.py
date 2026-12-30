import streamlit as st

overview_page = st.Page(
    "pages/0_Overview.py",
    title="Overview",
    icon=":material/dashboard:",
    default=True,
)

dataset_page = st.Page(
    "pages/1_Dataset.py",
    title="Dataset",
    icon=":material/database:",
)

dataset_manager_page = st.Page(
    "pages/1_Dataset_Manage.py",
    title="Manage data",
    icon=":material/edit_note:",
)

dataset_quality_page = st.Page(
    "pages/1_Dataset_Quality.py",
    title="Data quality",
    icon=":material/task_alt:",
)

configuration_page = st.Page(
    "pages/2_Configuration.py",
    title="Configuration",
    icon=":material/tune:",
)

timetable_page = st.Page(
    "pages/3_Results.py",
    title="Timetable",
    icon=":material/calendar_view_week:",
)

run_metrics_page = st.Page(
    "pages/5_Run_Metrics.py",
    title="Run metrics",
    icon=":material/speed:",
)

evaluation_page = st.Page(
    "pages/4_Evaluation.py",
    title="Evaluation",
    icon=":material/analytics:",
)


def get_navigation():
    return st.navigation(
        {
            "Workspace": [
                overview_page,
                dataset_page,
                dataset_manager_page,
                dataset_quality_page,
                configuration_page,
            ],
            "Analysis": [
                timetable_page,
                run_metrics_page,
                evaluation_page,
            ],
        }
    )
