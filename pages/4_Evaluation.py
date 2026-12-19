
import pandas as pd
import streamlit as st


# ==================================================
# PAGE HEADER
# ==================================================

st.title("Algorithm Evaluation")
st.caption(
    "Compare scheduling algorithms based on execution performance, "
    "timetable quality, and resource utilization."
)

st.divider()


# ==================================================
# MOCK EVALUATION DATA
# Temporary demonstration data.
# ==================================================

evaluation_data = pd.DataFrame(
    [
        {
            "Algorithm": "First-Fit",
            "Runtime (s)": 0.12,
            "Scheduled Exams": 112,
            "Unscheduled Exams": 8,
            "Soft Constraint Cost": 184.5,
            "Timeslots Used": 18,
            "Room Utilization (%)": 68.4,
        },
        {
            "Algorithm": "DSatur",
            "Runtime (s)": 0.85,
            "Scheduled Exams": 120,
            "Unscheduled Exams": 0,
            "Soft Constraint Cost": 126.0,
            "Timeslots Used": 16,
            "Room Utilization (%)": 74.2,
        },
        {
            "Algorithm": "DSatur + SA",
            "Runtime (s)": 4.32,
            "Scheduled Exams": 120,
            "Unscheduled Exams": 0,
            "Soft Constraint Cost": 82.5,
            "Timeslots Used": 15,
            "Room Utilization (%)": 79.6,
        },
    ]
)


# ==================================================
# EVALUATION OVERVIEW
# ==================================================

st.subheader("Evaluation Overview")

best_cost = evaluation_data["Soft Constraint Cost"].min()
fastest_runtime = evaluation_data["Runtime (s)"].min()
best_utilization = evaluation_data["Room Utilization (%)"].max()

metrics = [
    ("Lowest Soft Cost", f"{best_cost:.1f}"),
    ("Fastest Runtime", f"{fastest_runtime:.2f} s"),
    ("Highest Room Utilization", f"{best_utilization:.1f}%"),
    ("Algorithms Compared", len(evaluation_data)),
]

columns = st.columns(4)

for column, (label, value) in zip(columns, metrics):
    with column:
        with st.container(border=True):
            st.metric(label, value)


st.write("")


# ==================================================
# ALGORITHM COMPARISON
# ==================================================

st.subheader("Algorithm Comparison")

st.caption(
    "Compare the results produced by each scheduling algorithm."
)

with st.container(border=True):
    st.dataframe(
        evaluation_data,
        use_container_width=True,
        hide_index=True,
    )


st.write("")


# ==================================================
# PERFORMANCE COMPARISON
# ==================================================

st.subheader("Performance Analysis")

chart_col1, chart_col2 = st.columns(2, gap="large")

with chart_col1:
    with st.container(border=True):
        st.markdown("**Execution Runtime**")
        st.caption("Lower runtime indicates faster execution.")

        runtime_chart = evaluation_data.set_index("Algorithm")[
            ["Runtime (s)"]
        ]

        st.bar_chart(
            runtime_chart,
            use_container_width=True,
        )

with chart_col2:
    with st.container(border=True):
        st.markdown("**Soft Constraint Cost**")
        st.caption("Lower cost indicates a better timetable according to the objective.")

        cost_chart = evaluation_data.set_index("Algorithm")[
            ["Soft Constraint Cost"]
        ]

        st.bar_chart(
            cost_chart,
            use_container_width=True,
        )


st.write("")


# ==================================================
# SCHEDULING QUALITY
# ==================================================

st.subheader("Scheduling Quality")

quality_col1, quality_col2 = st.columns(2, gap="large")

with quality_col1:
    with st.container(border=True):
        st.markdown("**Scheduled Examinations**")

        scheduled_chart = evaluation_data.set_index("Algorithm")[
            ["Scheduled Exams", "Unscheduled Exams"]
        ]

        st.bar_chart(
            scheduled_chart,
            use_container_width=True,
        )

with quality_col2:
    with st.container(border=True):
        st.markdown("**Room Utilization**")
        st.caption("Percentage of available room capacity utilized.")

        utilization_chart = evaluation_data.set_index("Algorithm")[
            ["Room Utilization (%)"]
        ]

        st.bar_chart(
            utilization_chart,
            use_container_width=True,
        )


st.write("")


# ==================================================
# ALGORITHM INTERPRETATION
# ==================================================

st.subheader("Evaluation Summary")

with st.container(border=True):

    st.markdown("**First-Fit**")
    st.write(
        "Fast execution, but the greedy assignment strategy may leave "
        "some examinations unscheduled."
    )

    st.divider()

    st.markdown("**DSatur**")
    st.write(
        "Uses graph saturation to prioritize difficult examinations "
        "and can find feasible assignments through bounded backtracking."
    )

    st.divider()

    st.markdown("**DSatur + Simulated Annealing**")
    st.write(
        "Starts with a feasible schedule and searches for improvements "
        "to reduce soft-constraint penalties."
    )


# ==================================================
# EXPERIMENT CONFIGURATION
# ==================================================

st.write("")

st.subheader("Experiment Configuration")

with st.container(border=True):

    col1, col2 = st.columns(2)

    with col1:
        dataset_size = st.selectbox(
            "Dataset size",
            options=["Small", "Medium", "Large"],
            index=1,
        )

        number_of_runs = st.number_input(
            "Number of runs",
            min_value=1,
            max_value=100,
            value=10,
            step=1,
        )

    with col2:
        random_seed = st.number_input(
            "Base random seed",
            min_value=0,
            max_value=2_147_483_647,
            value=42,
            step=1,
        )

        compare_algorithms = st.multiselect(
            "Algorithms to compare",
            options=[
                "First-Fit",
                "DSatur",
                "DSatur + Simulated Annealing",
            ],
            default=[
                "First-Fit",
                "DSatur",
                "DSatur + Simulated Annealing",
            ],
        )

    st.info(
        "Experiment execution will be connected to the evaluation "
        "service after the scheduling algorithms are implemented."
    )


# ==================================================
# PAGE FOOTER
# ==================================================

st.divider()

st.caption(
    "Examination Scheduler · Algorithm Evaluation · Demonstration Data"
)
