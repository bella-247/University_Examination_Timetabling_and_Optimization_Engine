import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import plotly.express as px
import streamlit as st

from scheduler.data.exporter import export_evaluation_csv, export_evaluation_json
from scheduler.graph import compute_graph_metrics
from scheduler.services import EvaluationService, SchedulingService
from scheduler.ui.formatting import (
    bytes_from_exporter,
    evaluation_row,
)
from scheduler.ui.state import (
    get_comparison_runs,
    get_configuration,
    get_dataset,
    get_latest_run,
    get_problem,
    get_repeated_result,
    set_comparison_runs,
    set_repeated_result,
)

st.title("Algorithm Evaluation")
st.caption(
    "Compare scheduling algorithms by feasibility, objective quality, "
    "resource utilization, and runtime, and inspect repeated SA runs."
)
st.divider()

dataset = get_dataset()
configuration = get_configuration()
problem = get_problem()
if dataset is None:
    st.warning("Load a dataset before evaluating algorithms.")
    st.page_link("pages/1_Dataset.py", label="Go to Dataset")
    st.stop()
if configuration is None or problem is None:
    st.warning("Save a configuration before evaluating algorithms.")
    st.page_link("pages/2_Configuration.py", label="Go to Configuration")
    st.stop()

latest_run = get_latest_run()
st.subheader("Problem Preparation")
if problem.conflict_graph is not None:
    graph_metrics = compute_graph_metrics(problem.conflict_graph)
    prep_values = [
        ("Examinations", graph_metrics.vertex_count),
        ("Conflict Edges", graph_metrics.edge_count),
        ("Graph Density", f"{graph_metrics.density:.4f}"),
        ("Connected Components", graph_metrics.connected_components),
    ]
    prep_columns = st.columns(4)
    for column, (label, value) in zip(prep_columns, prep_values):
        with column:
            with st.container(border=True):
                st.metric(label, value)
    with st.expander("Conflict Graph Edges"):
        edge_rows = [
            {
                "Exam A": first_exam_id,
                "Exam B": second_exam_id,
                "Shared Students": weight,
            }
            for (first_exam_id, second_exam_id), weight in sorted(
                problem.conflict_graph.edge_weights.items()
            )
        ]
        if edge_rows:
            st.dataframe(
                pd.DataFrame(edge_rows),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No conflict edges exist in the current problem.")
else:
    st.info("Conflict graph data is unavailable.")
st.write("")
st.subheader("Algorithm Comparison")
st.caption(
    "Runs use the currently saved configuration, including its DSatur search "
    "limit and Simulated Annealing parameters."
)
st.caption(
    "Saved SA settings: max iterations "
    f"{configuration.sa_config.max_iterations}, "
    f"{configuration.sa_config.iterations_per_temperature} iterations per "
    f"temperature, seed {configuration.sa_config.seed}."
)
algorithm_options = {
    "First-Fit": ("FIRST_FIT", False),
    "DSatur": ("DSATUR", False),
    "DSatur + Simulated Annealing": ("DSATUR", True),
}
selected_algorithms = st.multiselect(
    "Algorithms to compare",
    options=list(algorithm_options.keys()),
    default=list(algorithm_options.keys()),
)
if st.button("Run Algorithm Comparison", type="primary"):
    if not selected_algorithms:
        st.warning("Select at least one algorithm.")
    else:
        runs = {}
        service = SchedulingService(problem, configuration)
        for label in selected_algorithms:
            algorithm, optimize = algorithm_options[label]
            try:
                with st.spinner(f"Running {label}..."):
                    run = service.run(algorithm=algorithm, optimize=optimize)
                runs[label] = run
            except Exception as error:
                st.error(f"{label} failed to execute: {error}")
        if runs:
            set_comparison_runs(runs)
            st.rerun()

comparison_runs = get_comparison_runs()
if comparison_runs:
    comparison_rows = [
        evaluation_row(run.evaluation) for run in comparison_runs.values()
    ]
    comparison_df = pd.DataFrame(comparison_rows)
    with st.container(border=True):
        st.dataframe(
            comparison_df,
            width="stretch",
            hide_index=True,
        )
        failed = [
            label
            for label, run in comparison_runs.items()
            if not run.ok or not run.feasible
        ]
        for label in failed:
            run = comparison_runs[label]
            st.warning(
                f"{label}: {run.status.value}. {run.reason or 'Not feasible.'}"
            )

    chart_col1, chart_col2 = st.columns(2, gap="large")
    with chart_col1:
        with st.container(border=True):
            st.markdown("**Objective Total by Algorithm**")
            st.caption("Lower objective total is better.")
            fig = px.bar(
                comparison_df,
                x="Algorithm",
                y="Objective Total",
                color="Algorithm",
            )
            st.plotly_chart(fig, width="stretch")
    with chart_col2:
        with st.container(border=True):
            st.markdown("**Runtime by Algorithm**")
            fig = px.bar(
                comparison_df,
                x="Algorithm",
                y="Runtime (s)",
                color="Algorithm",
            )
            st.plotly_chart(fig, width="stretch")

    chart_col3, chart_col4 = st.columns(2, gap="large")
    with chart_col3:
        with st.container(border=True):
            st.markdown("**Scheduled versus Unscheduled**")
            fig = px.bar(
                comparison_df,
                x="Algorithm",
                y=["Scheduled", "Unscheduled"],
                barmode="group",
            )
            st.plotly_chart(fig, width="stretch")
    with chart_col4:
        with st.container(border=True):
            st.markdown("**Room Utilization (%)**")
            fig = px.bar(
                comparison_df,
                x="Algorithm",
                y="Room Utilization (%)",
                color="Algorithm",
            )
            st.plotly_chart(fig, width="stretch")

    comparison_json = bytes_from_exporter(
        lambda path: export_evaluation_json(
            comparison_rows,
            path,
            metadata={"source": "algorithm_comparison"},
        ),
        "comparison.json",
    )
    comparison_csv = bytes_from_exporter(
        lambda path: export_evaluation_csv(
            [run.evaluation for run in comparison_runs.values()],
            path,
            metadata={"source": "algorithm_comparison"},
        ),
        "comparison.csv",
    )
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download Comparison JSON",
            data=comparison_json,
            file_name="algorithm_comparison.json",
            mime="application/json",
            width="stretch",
        )
    with col2:
        st.download_button(
            "Download Comparison CSV",
            data=comparison_csv,
            file_name="algorithm_comparison.csv",
            mime="text/csv",
            width="stretch",
        )
else:
    st.info("Run a comparison to see metrics and charts.")

if latest_run is not None and not comparison_runs:
    st.write("")
    st.subheader("Latest Scheduling Run")
    latest_df = pd.DataFrame([evaluation_row(latest_run.evaluation)])
    with st.container(border=True):
        st.dataframe(latest_df, width="stretch", hide_index=True)
        if latest_run.reason:
            st.caption(latest_run.reason)

st.write("")
st.subheader("Repeated Simulated Annealing Experiments")
st.caption(
    "Runs SA repeatedly from the same feasible initial timetable with "
    "different seeds and summarizes final objective costs."
)
exp_col1, exp_col2 = st.columns(2)
with exp_col1:
    number_of_runs = st.number_input(
        "Number of runs", min_value=1, max_value=20, value=3, step=1
    )
with exp_col2:
    base_seed = st.number_input(
        "Base random seed",
        min_value=0,
        max_value=2_147_483_647,
        value=int(configuration.sa_config.seed),
        step=1,
    )
if st.button("Run Repeated SA Experiments"):
    try:
        if latest_run is not None and latest_run.ok and latest_run.feasible:
            initial = latest_run
            source = "latest feasible run"
        else:
            with st.spinner("Building a feasible initial timetable..."):
                initial = SchedulingService(problem, configuration).run(
                    algorithm="DSATUR",
                    optimize=False,
                )
            source = "new DSatur construction"
        if not initial.ok or not initial.feasible:
            st.error(
                "Cannot run repeated SA experiments because no feasible "
                f"initial timetable is available ({initial.status.value}: "
                f"{initial.reason})."
            )
        else:
            with st.spinner(
                f"Running {int(number_of_runs)} SA experiment(s)..."
            ):
                repeated = EvaluationService.run_repeated_sa(
                    problem,
                    initial.timetable,
                    seeds=list(
                        range(
                            int(base_seed),
                            int(base_seed) + int(number_of_runs),
                        )
                    ),
                    base_config=configuration.sa_config,
                    sharing_policy=configuration.build_sharing_policy(),
                    objective_config=configuration.objective_config,
                    min_break_minutes=configuration.min_break_minutes,
                )
            set_repeated_result(repeated)
            st.success(f"Repeated experiments completed using {source}.")
            st.rerun()
    except Exception as error:
        st.error(f"Repeated experiments failed: {error}")

repeated = get_repeated_result()
if repeated is not None:
    summary = repeated.summary
    repeated_metrics = st.columns(4)
    summary_values = [
        ("Runs", summary.total_runs),
        ("Scheduled", summary.scheduled_runs),
        ("Failed", summary.failed_runs),
        (
            "Mean Final Cost",
            (
                f"{summary.mean_final_cost:.4f}"
                if summary.mean_final_cost is not None
                else "N/A"
            ),
        ),
    ]
    for column, (label, value) in zip(repeated_metrics, summary_values):
        with column:
            with st.container(border=True):
                st.metric(label, value)
    repeated_metrics = st.columns(4)
    summary_values = [
        (
            "Minimum Final Cost",
            (
                f"{summary.min_final_cost:.4f}"
                if summary.min_final_cost is not None
                else "N/A"
            ),
        ),
        (
            "Maximum Final Cost",
            (
                f"{summary.max_final_cost:.4f}"
                if summary.max_final_cost is not None
                else "N/A"
            ),
        ),
        (
            "Std. Dev.",
            (
                f"{summary.std_final_cost:.4f}"
                if summary.std_final_cost is not None
                else "N/A"
            ),
        ),
        ("Improved Runs", summary.improved_run_count),
    ]
    for column, (label, value) in zip(repeated_metrics, summary_values):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    repeated_df = pd.DataFrame(
        [
            {
                "Seed": record.seed,
                "Status": record.evaluation.status.value,
                "Feasible": record.evaluation.feasible,
                "Zero Enrollment": record.evaluation.zero_enrollment_examinations,
                "Initial Objective": record.evaluation.initial_objective_total,
                "Final Objective": record.evaluation.final_objective_total,
                "Improvement (%)": record.evaluation.improvement_percentage,
                "Iterations": record.evaluation.iterations,
                "Runtime (s)": record.evaluation.execution_time_seconds,
                "Policy Status": record.evaluation.policy_status,
            }
            for record in repeated.runs
        ]
    )
    with st.container(border=True):
        st.markdown("**Run Results**")
        st.dataframe(repeated_df, width="stretch", hide_index=True)
    if len(repeated.runs) > 0:
        with st.container(border=True):
            st.markdown("**Final Objective by Seed**")
            fig = px.bar(
                repeated_df,
                x="Seed",
                y="Final Objective",
                color="Status",
            )
            st.plotly_chart(fig, width="stretch")

    repeated_json = bytes_from_exporter(
        lambda path: export_evaluation_json(
            [record.evaluation.as_dict() for record in repeated.runs],
            path,
            metadata={"source": "repeated_sa_experiments"},
        ),
        "repeated.json",
    )
    repeated_csv = bytes_from_exporter(
        lambda path: export_evaluation_csv(
            [record.evaluation for record in repeated.runs],
            path,
            metadata={"source": "repeated_sa_experiments"},
        ),
        "repeated.csv",
    )
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download Repeated Runs JSON",
            data=repeated_json,
            file_name="repeated_sa_evaluation.json",
            mime="application/json",
            width="stretch",
        )
    with col2:
        st.download_button(
            "Download Repeated Runs CSV",
            data=repeated_csv,
            file_name="repeated_sa_evaluation.csv",
            mime="text/csv",
            width="stretch",
        )

st.write("")
with st.expander("Evaluation Notes"):
    st.write(
        "INFEASIBLE is reported only by exhaustive DSatur search when no "
        "search limit or unverified room-sharing policy blocked the search. "
        "First-Fit failures and limited DSatur searches are reported as "
        "SEARCH_LIMIT_REACHED. The objective is evaluated separately from "
        "hard constraints, and validation is performed independently of "
        "algorithm flags."
    )
    st.write(
        "Simulated Annealing preserves the best feasible timetable separately "
        "from the current search state and validates the final best timetable."
    )

st.divider()
st.caption("Examination Scheduler · Algorithm Evaluation")
