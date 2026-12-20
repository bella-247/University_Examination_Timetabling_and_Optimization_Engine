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

configuration_page = st.Page(
    "pages/2_Configuration.py",
    title="Configuration",
    icon=":material/tune:",
)

results_page = st.Page(
    "pages/3_Results.py",
    title="Results",
    icon=":material/calendar_view_week:",
)

run_metrics_page = st.Page(
    "pages/5_Run_Metrics.py",
    title="Run Metrics",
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
                configuration_page,
            ],
            "Analysis": [
                results_page,
                run_metrics_page,
                evaluation_page,
            ],
        }
    )
