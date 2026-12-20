import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import plotly.express as px
import streamlit as st

from scheduler.ui.formatting import room_occupancy_dataframe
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
    obj_cols = st.columns(6)
    obj_metrics = [
        ("Total", f"{evaluation.objective_total:.4f}"),
        ("Fairness", f"{evaluation.fairness:.4f}"),
        ("Utilization", f"{evaluation.utilization:.4f}"),
        ("Fragmentation", f"{evaluation.fragmentation:.4f}"),
        ("Convenience", f"{evaluation.convenience:.4f}"),
        ("Compactness", f"{evaluation.compactness:.4f}"),
    ]
    for col, (lbl, val) in zip(obj_cols, obj_metrics):
        col.metric(lbl, val, border=True)

    optimization = run.optimization_result
    if optimization is None or not optimization.history:
        st.info("No Simulated Annealing optimization history recorded for this run.")
    else:
        history_df = pd.DataFrame(
            [
                {
                    "Iteration": entry.iteration,
                    "Current Cost": entry.current_cost,
                    "Best-so-far Cost": entry.best_cost,
                    "Temperature": entry.temperature,
                    "Event": entry.event,
                    "Move Type": entry.move_type or "",
                }
                for entry in optimization.history
            ]
        )
        step = max(1, len(history_df) // 500)
        chart_df = pd.concat(
            [history_df.iloc[::step], history_df.tail(1)]
        ).drop_duplicates(subset=["Iteration"])
        fig = px.line(
            chart_df,
            x="Iteration",
            y=["Current Cost", "Best-so-far Cost"],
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
