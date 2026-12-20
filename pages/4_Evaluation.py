import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import streamlit as st

from scheduler.data.exporter import export_evaluation_csv, export_evaluation_json
from scheduler.graph import compute_graph_metrics
from scheduler.services import EvaluationService, SchedulingService
from scheduler.ui.charts import (
    grouped_horizontal_bar_chart_option,
    horizontal_bar_chart_option,
)
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.components.status_badge import render_status_badge
from scheduler.ui.formatting import (
    bytes_from_exporter,
    evaluation_row,
    policy_status_style,
    scheduling_status_style,
)
from scheduler.ui.state import (
    get_comparison_runs,
    get_configuration,
    get_dataset,
    get_latest_run,
    get_problem,
    get_repeated_result,
    initialize_state,
    set_comparison_runs,
    set_repeated_result,
)

initialize_state()

render_page_header(
    eyebrow="Analysis",
    title="Evaluation",
    description=(
        "Compare scheduling algorithms by feasibility, objective quality, "
        "resource utilization, and runtime, and inspect repeated Simulated "
        "Annealing runs."
    ),
)

dataset = get_dataset()
configuration = get_configuration()
problem = get_problem()

if dataset is None:
    st.warning(
        "Load a dataset before evaluating algorithms.",
        title="Dataset required",
    )
    st.page_link(
        "pages/1_Dataset.py",
        label="Go to Dataset",
        icon=":material/database:",
    )
    st.stop()
if configuration is None or problem is None:
    st.warning(
        "Save a configuration before evaluating algorithms.",
        title="Configuration required",
    )
    st.page_link(
        "pages/2_Configuration.py",
        label="Go to Configuration",
        icon=":material/tune:",
    )
    st.stop()

latest_run = get_latest_run()

st.subheader("Problem preparation")
if problem.conflict_graph is None:
    st.info("Conflict graph data is unavailable.")
else:
    graph_metrics = compute_graph_metrics(problem.conflict_graph)
    render_metric_grid(
        [
            MetricSpec(
                "Examinations",
                graph_metrics.vertex_count,
                "Examinations represented in the conflict graph.",
            ),
            MetricSpec(
                "Conflict edges",
                graph_metrics.edge_count,
                "Pairs of examinations with at least one shared student.",
            ),
            MetricSpec(
                "Graph density",
                f"{graph_metrics.density:.4f}",
                "Share of possible examination pairs that conflict.",
            ),
            MetricSpec(
                "Connected components",
                graph_metrics.connected_components,
                "Independent conflict-graph components.",
            ),
        ]
    )
    with st.expander("Conflict graph edges", icon=":material/table_view:"):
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
                alt="Conflict graph edges and shared-student counts.",
            )
        else:
            st.info("No conflict edges exist in the current problem.")

st.subheader("Algorithm comparison", icon=":material/analytics:")
st.caption(
    "Each run uses the currently saved configuration, including its DSatur "
    "search limit and Simulated Annealing parameters."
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
    key="evaluation_algorithms",
)

action_col, settings_col = st.columns(
    [1, 3],
    vertical_alignment="center",
)
with action_col:
    run_comparison = st.button(
        "Run algorithm comparison",
        type="primary",
        icon=":material/play_arrow:",
        key="evaluation_run_comparison",
        width="stretch",
    )
with settings_col:
    st.caption(
        f"Saved SA settings: max iterations "
        f"{configuration.sa_config.max_iterations}, "
        f"{configuration.sa_config.iterations_per_temperature} iterations per "
        f"temperature, seed {configuration.sa_config.seed}."
    )

if run_comparison:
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
    summary_df = comparison_df[
        [
            "Algorithm",
            "Status",
            "Feasible",
            "Objective Total",
            "Hard Violations",
            "Scheduled",
            "Unscheduled",
            "Room Utilization (%)",
            "Runtime (s)",
            "Policy Status",
        ]
    ].copy()
    summary_df["Status"] = summary_df["Status"].map(
        lambda value: scheduling_status_style(value).label
    )
    summary_df["Policy Status"] = summary_df["Policy Status"].map(
        lambda value: policy_status_style(value).label
    )
    st.dataframe(
        summary_df,
        width="stretch",
        hide_index=True,
        alt="Algorithm comparison summary with feasibility, objective total, "
        "violations, allocation, utilization, runtime, and policy status.",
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

    with st.expander("View full comparison metrics"):
        st.dataframe(
            comparison_df,
            width="stretch",
            hide_index=True,
            alt="Full algorithm comparison metrics table.",
        )

    chart_col1, chart_col2 = st.columns(2, gap="large")
    with chart_col1:
        st.markdown("**Objective total by algorithm**")
        st.caption("Lower objective total is better.")
        st.echarts_chart(
            horizontal_bar_chart_option(
                comparison_df,
                category_column="Algorithm",
                value_column="Objective Total",
                value_name="Objective total",
            ),
            height=280,
            alt="Objective total by algorithm; lower is better.",
        )
    with chart_col2:
        st.markdown("**Runtime by algorithm**")
        st.caption("Wall-clock scheduling and evaluation time in seconds.")
        st.echarts_chart(
            horizontal_bar_chart_option(
                comparison_df,
                category_column="Algorithm",
                value_column="Runtime (s)",
                value_name="Runtime (s)",
            ),
            height=280,
            alt="Runtime in seconds by algorithm.",
        )

    chart_col3, chart_col4 = st.columns(2, gap="large")
    with chart_col3:
        st.markdown("**Scheduled versus unscheduled**")
        st.caption("Examination counts in each final timetable.")
        st.echarts_chart(
            grouped_horizontal_bar_chart_option(
                comparison_df,
                category_column="Algorithm",
                series_columns=("Scheduled", "Unscheduled"),
                value_name="Examinations",
            ),
            height=280,
            alt="Scheduled and unscheduled examination counts by algorithm.",
        )
    with chart_col4:
        st.markdown("**Room utilization**")
        st.caption("Share of usable room capacity consumed.")
        utilization_df = comparison_df.assign(
            **{
                "Room utilization share": (
                    comparison_df["Room Utilization (%)"] / 100.0
                )
            }
        )
        st.echarts_chart(
            horizontal_bar_chart_option(
                utilization_df,
                category_column="Algorithm",
                value_column="Room utilization share",
                value_name="Room utilization",
                value_formatter="percent",
            ),
            height=280,
            alt="Room utilization percentage by algorithm.",
        )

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
    st.markdown("**Export comparison**")
    export_col1, export_col2 = st.columns(2)
    with export_col1:
        st.download_button(
            "Download comparison JSON",
            data=comparison_json,
            file_name="algorithm_comparison.json",
            mime="application/json",
            width="stretch",
            key="evaluation_download_comparison_json",
        )
    with export_col2:
        st.download_button(
            "Download comparison CSV",
            data=comparison_csv,
            file_name="algorithm_comparison.csv",
            mime="text/csv",
            width="stretch",
            key="evaluation_download_comparison_csv",
        )
else:
    st.info(
        "Run a comparison to see metrics, charts, and exports.",
        title="No comparison yet",
    )

if latest_run is not None and not comparison_runs:
    st.subheader("Latest scheduling run", icon=":material/history:")
    with st.container(horizontal=True):
        render_status_badge(latest_run.status)
        render_status_badge(
            latest_run.evaluation.policy_status,
            kind="policy",
        )
    render_metric_grid(
        [
            MetricSpec(
                "Objective total",
                f"{latest_run.evaluation.objective_total:.4f}",
                "Combined soft-constraint penalty; lower is better.",
            ),
            MetricSpec(
                "Hard violations",
                latest_run.evaluation.hard_violation_count,
                "Independent hard-constraint violations.",
            ),
            MetricSpec(
                "Scheduled",
                latest_run.evaluation.scheduled_examinations,
                "Examinations placed in the latest timetable.",
            ),
            MetricSpec(
                "Runtime",
                f"{latest_run.evaluation.execution_time_seconds:.4f} s",
                "Latest run runtime.",
            ),
        ]
    )
    with st.expander("View full latest-run metrics"):
        st.dataframe(
            pd.DataFrame([evaluation_row(latest_run.evaluation)]),
            width="stretch",
            hide_index=True,
            alt="Full metrics for the latest scheduling run.",
        )
    if latest_run.reason:
        st.caption(latest_run.reason)

st.subheader(
    "Repeated Simulated Annealing experiments",
    icon=":material/play_arrow:",
)
st.caption(
    "Runs SA repeatedly from the same feasible initial timetable with "
    "different seeds and summarizes final objective costs."
)

exp_col1, exp_col2 = st.columns(2)
with exp_col1:
    number_of_runs = st.number_input(
        "Number of runs",
        min_value=1,
        max_value=20,
        value=3,
        step=1,
        key="evaluation_repeat_count",
    )
with exp_col2:
    base_seed = st.number_input(
        "Base random seed",
        min_value=0,
        max_value=2_147_483_647,
        value=int(configuration.sa_config.seed),
        step=1,
        key="evaluation_repeat_seed",
    )

if st.button(
    "Run repeated SA experiments",
    icon=":material/play_arrow:",
    key="evaluation_run_repeated",
):
    try:
        if latest_run is not None and latest_run.ok and latest_run.feasible:
            initial = latest_run
        else:
            with st.spinner("Building a feasible initial timetable..."):
                initial = SchedulingService(problem, configuration).run(
                    algorithm="DSATUR",
                    optimize=False,
                )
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
            st.rerun()
    except Exception as error:
        st.error(f"Repeated experiments failed: {error}")

repeated = get_repeated_result()
if repeated is not None:
    summary = repeated.summary

    def summary_value(value: float | None) -> str:
        return f"{value:.4f}" if value is not None else "N/A"

    render_metric_grid(
        [
            MetricSpec("Runs", summary.total_runs),
            MetricSpec("Scheduled runs", summary.scheduled_runs),
            MetricSpec("Failed runs", summary.failed_runs),
            MetricSpec(
                "Mean final cost",
                summary_value(summary.mean_final_cost),
            ),
            MetricSpec(
                "Minimum final cost",
                summary_value(summary.min_final_cost),
            ),
            MetricSpec(
                "Maximum final cost",
                summary_value(summary.max_final_cost),
            ),
            MetricSpec(
                "Std. dev.",
                summary_value(summary.std_final_cost),
            ),
            MetricSpec("Improved runs", summary.improved_run_count),
        ]
    )

    repeated_rows = [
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
    repeated_df = pd.DataFrame(repeated_rows)

    if repeated.runs:
        st.markdown("**Run results**")
        st.dataframe(
            repeated_df,
            width="stretch",
            hide_index=True,
            alt="Repeated Simulated Annealing runs by seed with objective, "
            "improvement, iterations, runtime, and policy status.",
        )

        chart_df = pd.DataFrame(
            [
                {
                    "Seed": str(record.seed),
                    "Final Objective": (
                        record.evaluation.final_objective_total
                    ),
                    "Status": scheduling_status_style(
                        record.evaluation.status
                    ).label,
                }
                for record in repeated.runs
            ]
        )
        wide_df = chart_df.pivot(
            index="Seed",
            columns="Status",
            values="Final Objective",
        ).reindex(chart_df["Seed"].tolist())
        wide_df = wide_df.reset_index()
        status_columns = [
            column for column in wide_df.columns if column != "Seed"
        ]
        st.markdown("**Final objective by seed**")
        st.caption("Colored by run status; lower final objective is better.")
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {
                    "trigger": "axis",
                    "axisPointer": {"type": "shadow"},
                },
                "grid": {
                    "left": 16,
                    "right": 20,
                    "top": 44,
                    "bottom": 56,
                    "containLabel": True,
                },
                "dataset": {"source": wide_df},
                "xAxis": {
                    "type": "category",
                    "name": "Seed",
                    "nameLocation": "middle",
                    "nameGap": 30,
                    "axisLabel": {
                        "interval": 0,
                        "rotate": 45 if len(wide_df) > 10 else 0,
                    },
                },
                "yAxis": {
                    "type": "value",
                    "name": "Final objective",
                },
                "series": [
                    {
                        "type": "bar",
                        "name": status,
                        "barMaxWidth": 44,
                        "encode": {
                            "x": "Seed",
                            "y": status,
                        },
                    }
                    for status in status_columns
                ],
            },
            height=340,
            alt="Final objective by random seed for repeated Simulated "
            "Annealing runs, colored by run status.",
        )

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
    st.markdown("**Export repeated runs**")
    export_col1, export_col2 = st.columns(2)
    with export_col1:
        st.download_button(
            "Download repeated runs JSON",
            data=repeated_json,
            file_name="repeated_sa_evaluation.json",
            mime="application/json",
            width="stretch",
            key="evaluation_download_repeated_json",
        )
    with export_col2:
        st.download_button(
            "Download repeated runs CSV",
            data=repeated_csv,
            file_name="repeated_sa_evaluation.csv",
            mime="text/csv",
            width="stretch",
            key="evaluation_download_repeated_csv",
        )

with st.expander("Evaluation notes"):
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
