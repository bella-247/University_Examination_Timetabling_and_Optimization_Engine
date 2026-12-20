import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import plotly.express as px
import streamlit as st

from scheduler.ui.formatting import (
    optimization_history_dataframe,
    room_occupancy_dataframe,
)
from scheduler.ui.state import (
    get_latest_run,
    get_problem,
    initialize_state,
)

initialize_state()

st.title("Run Metrics")
st.caption(
    "Runtime, objective breakdown, Simulated Annealing convergence, and "
    "independent constraint validation for the latest scheduling run."
)

problem = get_problem()
run = get_latest_run()

if problem is None or run is None:
    st.info(
        "No scheduling run is available yet. Load a dataset, save a "
        "configuration, and run the scheduler first."
    )
    st.page_link("pages/2_Configuration.py", label="Go to Configuration")
    st.stop()

evaluation = run.evaluation

st.subheader("Performance & Validation Summary")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Objective Total", f"{evaluation.objective_total:.4f}", border=True)
c2.metric("Hard Violations", evaluation.hard_violation_count, border=True)
policy_short = (
    "Verified"
    if evaluation.policy_status in {"VERIFIED", "ALLOWED"}
    else "Unverified"
    if "UNVERIFIED" in evaluation.policy_status
    else evaluation.policy_status.title()
)
c3.metric(
    "Policy Status",
    policy_short,
    help=f"Technical status: {evaluation.policy_status}",
    border=True,
)
c4.metric(
    "Runtime",
    f"{evaluation.execution_time_seconds:.4f} s",
    border=True,
)

st.caption(
    f"Effective algorithm: **{run.algorithm}** · "
    f"Search nodes: **{evaluation.search_nodes}** · "
    f"SA iterations: **{evaluation.iterations}** · "
    f"Allocation calls: **{evaluation.allocation_calls}**"
)

obj_tab, occ_tab, val_tab = st.tabs(
    [
        "Objective & Optimization",
        "Room Occupancy Timeline",
        "Constraint Validation",
    ]
)

with obj_tab:
    st.caption(
        "Soft-constraint penalty breakdown and Simulated Annealing convergence."
    )
    breakdown = evaluation.objective_breakdown
    obj_cols = st.columns(5)
    obj_metrics = [
        ("Total", f"{breakdown.total:.4f}"),
        ("Consecutive", f"{breakdown.consecutive_penalty:.4f}"),
        ("Excessive Gap", f"{breakdown.excessive_gap_penalty:.4f}"),
        ("Daily Load", f"{breakdown.daily_load_penalty:.4f}"),
        ("Utilization Cost", f"{breakdown.utilization_cost:.4f}"),
    ]
    for col, (lbl, val) in zip(obj_cols, obj_metrics):
        col.metric(lbl, val, border=True)

    history_df = optimization_history_dataframe(run.optimization_result)
    if history_df.empty:
        st.info("No Simulated Annealing optimization history recorded for this run.")
    else:
        fig = px.line(
            history_df,
            x="Iteration",
            y=["Current Cost", "Best Cost"],
            title="Simulated Annealing Convergence",
        )
        st.plotly_chart(fig, width="stretch")
        with st.expander("View last 100 SA iterations"):
            st.dataframe(
                history_df.tail(100),
                width="stretch",
                hide_index=True,
            )

with occ_tab:
    st.caption(
        "Room-by-room examination intervals and usable-capacity context."
    )
    timeline_df = room_occupancy_dataframe(problem, run.timetable)
    if timeline_df.empty:
        st.info("No room occupancy exists for this timetable.")
    else:
        rooms = sorted(timeline_df["Room ID"].unique().tolist())
        selected_room = st.selectbox(
            "Filter by room",
            ["All rooms"] + rooms,
            key="run_metrics_room_filter",
        )
        filtered_tl = (
            timeline_df
            if selected_room == "All rooms"
            else timeline_df[timeline_df["Room ID"] == selected_room]
        )
        st.dataframe(filtered_tl, width="stretch", hide_index=True)

with val_tab:
    st.caption(
        "Independent hard-constraint verification against H1–H14."
    )
    report = run.validation_report
    if report.feasible:
        st.success(
            f"All hard constraints satisfied (0 violations, "
            f"policy status: {report.policy_status})."
        )
    else:
        st.error(
            f"Validation found {len(report.violations)} violation(s) "
            f"(policy status: {report.policy_status})."
        )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Code": v.code,
                        "Constraint": v.constraint,
                        "Message": v.message,
                        "Entities": ", ".join(v.entities),
                    }
                    for v in report.violations
                ]
            ),
            width="stretch",
            hide_index=True,
        )
