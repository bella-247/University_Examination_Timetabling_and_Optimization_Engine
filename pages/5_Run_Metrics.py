import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import streamlit as st

from scheduler.services import (
    build_peak_demand_summary,
    build_student_load_summary,
)
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.components.status_badge import render_status_badge
from scheduler.ui.formatting import (
    optimization_history_dataframe,
    peak_demand_caption,
    room_occupancy_dataframe,
    student_load_caption,
    validation_violations_dataframe,
)
from scheduler.ui.state import (
    get_latest_run,
    get_problem,
    initialize_state,
)

initialize_state()

render_page_header(
    eyebrow="Analysis",
    title="Run metrics",
    description=(
        "Runtime, objective breakdown, Simulated Annealing convergence, and "
        "independent constraint validation for the latest scheduling run."
    ),
    help_content=(
        "Inspect how the latest run performed and whether its result passes "
        "independent constraint validation. Use the objective breakdown and "
        "convergence details to diagnose a run, then adjust Configuration if needed."
    ),
)

problem = get_problem()
run = get_latest_run()

if problem is None or run is None:
    st.info(
        "No scheduling run is available yet. Load a dataset, save a "
        "configuration, and run the scheduler first.",
        title="No run metrics",
    )
    st.page_link(
        "pages/3_Results.py",
        label="Open timetable",
        icon=":material/calendar_view_week:",
    )
    st.page_link(
        "pages/2_Configuration.py",
        label="Go to Configuration",
        icon=":material/tune:",
    )
    st.stop()

evaluation = run.evaluation

with st.container(horizontal=True):
    render_status_badge(run.status)
    render_status_badge(evaluation.policy_status, kind="policy")
st.caption(
    f"Effective algorithm: **{run.algorithm}** · "
    f"Search nodes: **{evaluation.search_nodes}** · "
    f"SA iterations: **{evaluation.iterations}** · "
    f"Allocation calls: **{evaluation.allocation_calls}**"
)

render_metric_grid(
    [
        MetricSpec(
            "Objective total",
            f"{evaluation.objective_total:.4f}",
            "Combined soft-constraint penalty; lower is better.",
        ),
        MetricSpec(
            "Hard violations",
            evaluation.hard_violation_count,
            "Independent hard-constraint violations in the final timetable.",
        ),
        MetricSpec(
            "Scheduled",
            evaluation.scheduled_examinations,
            "Examinations placed in the final timetable.",
        ),
        MetricSpec(
            "Runtime",
            f"{evaluation.execution_time_seconds:.4f} s",
            "Total scheduling and evaluation runtime.",
        ),
    ]
)

peak_demand = build_peak_demand_summary(problem, run.timetable)
if peak_demand is not None:
    st.caption(peak_demand_caption(peak_demand))

active_view = (
    st.segmented_control(
        "Run metrics view",
        [
            "Objective & optimization",
            "Room occupancy",
            "Constraint validation",
        ],
        default="Objective & optimization",
        key="run_metrics_view",
        label_visibility="collapsed",
    )
    or "Objective & optimization"
)

if active_view == "Objective & optimization":
    st.caption(
        "Soft-constraint penalties and the Simulated Annealing search "
        "trajectory."
    )
    render_metric_grid(
        [
            MetricSpec(
                "Fairness",
                f"{evaluation.fairness:.4f}",
                "Fairness penalty component.",
            ),
            MetricSpec(
                "Utilization",
                f"{evaluation.utilization:.4f}",
                "Room utilization penalty component.",
            ),
            MetricSpec(
                "Fragmentation",
                f"{evaluation.fragmentation:.4f}",
                "Fragmentation penalty component.",
            ),
            MetricSpec(
                "Convenience",
                f"{evaluation.convenience:.4f}",
                "Student convenience penalty component.",
            ),
            MetricSpec(
                "Compactness",
                f"{evaluation.compactness:.4f}",
                "Compactness penalty component.",
            ),
        ],
        columns=5,
    )

    student_load = build_student_load_summary(problem, run.timetable)
    st.caption(student_load_caption(student_load))

    history_df = optimization_history_dataframe(run.optimization_result)
    if history_df.empty:
        st.info(
            "No Simulated Annealing optimization history was recorded for "
            "this run.",
            title="Optimization history unavailable",
        )
    else:
        step = max(1, len(history_df) // 500)
        chart_df = (
            pd.concat([history_df.iloc[::step], history_df.tail(1)])
            .drop_duplicates(subset=["Iteration"])
            .reset_index(drop=True)
        )
        st.markdown("**Simulated Annealing convergence**")
        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis"},
                "grid": {
                    "left": 64,
                    "right": 24,
                    "top": 48,
                    "bottom": 44,
                },
                "dataset": {"source": chart_df},
                "xAxis": {
                    "type": "value",
                    "name": "Iteration",
                    "nameLocation": "middle",
                    "nameGap": 30,
                },
                "yAxis": {"type": "value", "name": "Cost"},
                "series": [
                    {
                        "type": "line",
                        "name": "Current Cost",
                        "showSymbol": False,
                        "encode": {
                            "x": "Iteration",
                            "y": "Current Cost",
                        },
                    },
                    {
                        "type": "line",
                        "name": "Best-so-far Cost",
                        "showSymbol": False,
                        "encode": {
                            "x": "Iteration",
                            "y": "Best-so-far Cost",
                        },
                    },
                ],
            },
            height=340,
            alt=(
                "Simulated annealing convergence: current cost and best-so-far "
                "cost by iteration"
            ),
        )
        with st.expander("View last 100 SA iterations"):
            st.dataframe(
                history_df.tail(100),
                width="stretch",
                hide_index=True,
                alt="Last 100 Simulated Annealing iterations with cost, "
                "temperature, and move details.",
            )

elif active_view == "Room occupancy":
    st.caption(
        "Room-by-room examination intervals and usable-capacity context."
    )
    timeline_df = room_occupancy_dataframe(problem, run.timetable)
    if timeline_df.empty:
        st.info(
            "No room occupancy exists for this timetable.",
            title="No room allocations",
        )
    else:
        rooms = sorted(timeline_df["Room ID"].unique().tolist())
        selected_room = st.selectbox(
            "Filter by room",
            ["All rooms"] + rooms,
            key="run_metrics_room_filter",
        )
        filtered_timeline = (
            timeline_df
            if selected_room == "All rooms"
            else timeline_df[timeline_df["Room ID"] == selected_room]
        )
        capacity_issues = int(
            (~filtered_timeline["Within usable capacity"].astype(bool)).sum()
        )
        if capacity_issues:
            st.warning(
                f"{capacity_issues} room-date interval(s) exceed usable "
                "capacity at peak occupancy."
            )
        st.dataframe(
            filtered_timeline,
            width="stretch",
            hide_index=True,
            alt="Room occupancy intervals with examination, student count, "
            "usable capacity, and overlap context.",
        )

else:
    st.caption(
        "Independent hard-constraint verification against H1–H14, reported "
        "separately from solver status."
    )
    report = run.validation_report
    if report.feasible:
        st.success(
            "All hard constraints satisfied (0 violations).",
            title="Validation passed",
        )
    else:
        st.error(
            f"Validation found {len(report.violations)} violation(s).",
            title="Validation failed",
        )
        st.dataframe(
            validation_violations_dataframe(report),
            width="stretch",
            hide_index=True,
            alt="Independent constraint violations for the latest run.",
        )
