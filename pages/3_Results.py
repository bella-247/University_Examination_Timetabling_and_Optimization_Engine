import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
import plotly.express as px
import streamlit as st

from scheduler.data.exporter import (
    build_timetable_export,
    export_allocations_csv,
    export_evaluation_json,
    export_timetable_csv,
)
from scheduler.services import SchedulingService
from scheduler.services.presentation_service import build_timetable_groupings
from scheduler.ui.formatting import (
    bytes_from_exporter,
    json_bytes,
    room_occupancy_dataframe,
    timetable_dataframe,
    validation_violations_dataframe,
)
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    get_latest_run,
    get_problem,
    set_latest_run,
)

st.title("Scheduling Results")
st.caption(
    "Run the configured scheduler, inspect the timetable, review independent "
    "validation, and export the results."
)
st.divider()

dataset = get_dataset()
configuration = get_configuration()
problem = get_problem()
if dataset is None:
    st.warning("Load a dataset before running the scheduler.")
    st.page_link("pages/1_Dataset.py", label="Go to Dataset")
    st.stop()
if configuration is None or problem is None:
    st.warning("Save a configuration before running the scheduler.")
    st.page_link("pages/2_Configuration.py", label="Go to Configuration")
    st.stop()

with st.container(border=True):
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("**Configured Run**")
        st.write(
            f"Base algorithm: **{configuration.algorithm}** · "
            "Simulated Annealing: "
            f"**{'Enabled' if configuration.enable_simulated_annealing else 'Disabled'}**"
        )
        st.caption(
            "Engine state is held in this Streamlit session. Saving a new "
            "configuration clears previous results."
        )
    with col2:
        if st.button("Run Scheduling Engine", type="primary"):
            try:
                with st.spinner("Running scheduling engine..."):
                    result = SchedulingService(problem, configuration).run(
                        algorithm=configuration.algorithm,
                        optimize=configuration.enable_simulated_annealing,
                    )
                set_latest_run(result)
                st.rerun()
            except Exception as error:
                st.error(f"Scheduling run failed: {error}")

run = get_latest_run()
if run is None:
    st.write("")
    st.info(
        "No scheduling result is available yet. Click Run Scheduling Engine "
        "above to generate a timetable."
    )
    st.divider()
    st.caption("Examination Scheduler · Scheduling Results")
    st.stop()

st.write("")
st.subheader("Scheduling Overview")
if run.ok and run.feasible:
    st.success("Timetable generated and independently validated as feasible.")
else:
    st.error(
        f"Run status: {run.status.value}. "
        f"{run.reason or 'Independent validation did not establish feasibility.'}"
    )
if run.validation_report.has_unverified_policy:
    st.warning(
        "Room-sharing policy is unverified. Different examinations sharing a "
        "room blocked scheduling or remain unverified; the system does not "
        "treat this as proof of infeasibility."
    )
if run.reason_code:
    st.caption(f"Reason code: {run.reason_code}")

evaluation = run.evaluation
total_exams = len(dataset.examinations)
scheduled_exams = evaluation.scheduled_examinations
completion = scheduled_exams / total_exams if total_exams else 0.0
completion = max(0.0, min(1.0, completion))
metrics = [
    ("Total Exams", total_exams),
    ("Scheduled", scheduled_exams),
    ("Unscheduled", evaluation.unscheduled_examinations),
    ("Completion", f"{completion:.1%}"),
]
columns = st.columns(4)
for column, (label, value) in zip(columns, metrics):
    with column:
        with st.container(border=True):
            st.metric(label, value)

columns = st.columns(4)
with columns[0]:
    st.metric("Objective Total", f"{evaluation.objective_total:.4f}", border=True)
with columns[1]:
    st.metric("Hard Violations", evaluation.hard_violation_count, border=True)
with columns[2]:
    policy_short = (
        "Verified"
        if evaluation.policy_status in {"VERIFIED", "ALLOWED"}
        else "Unverified"
        if "UNVERIFIED" in evaluation.policy_status
        else evaluation.policy_status.title()
    )
    st.metric(
        "Policy Status",
        policy_short,
        help=f"Technical status: {evaluation.policy_status}",
        border=True,
    )
with columns[3]:
    st.metric(
        "Runtime",
        f"{evaluation.execution_time_seconds:.4f} s",
        border=True,
    )

st.caption(
    f"Effective algorithm: {run.algorithm} · "
    f"Search nodes: {evaluation.search_nodes} · "
    f"SA iterations: {evaluation.iterations} · "
    f"Allocation calls: {evaluation.allocation_calls}"
)
if evaluation.zero_enrollment_examinations:
    st.info(
        "Zero-enrollment examinations are schedulable with empty room "
        "allocations and are reported explicitly: "
        + ", ".join(evaluation.zero_enrollment_exam_ids)
        + "."
    )

st.write("")
st.subheader("Objective and Optimization")
optimization = run.optimization_result
optimization_succeeded = optimization is not None and optimization.ok
if optimization_succeeded:
    objective_costs = [
        ("Initial Objective", optimization.initial_objective.total),
        ("Current SA Cost", optimization.current_objective.total),
        ("Best-so-far Cost", optimization.best_objective.total),
        ("Final Objective", evaluation.objective_total),
    ]
else:
    objective_costs = [
        ("Initial Objective", evaluation.objective_total),
        ("Current SA Cost", None),
        ("Best-so-far Cost", None),
        ("Final Objective", evaluation.objective_total),
    ]
objective_columns = st.columns(4)
for column, (label, value) in zip(objective_columns, objective_costs):
    with column:
        with st.container(border=True):
            st.metric(
                label,
                f"{value:.4f}" if value is not None else "N/A",
            )
st.caption(
    "Final objective is computed from the independently validated final "
    "timetable; after successful Simulated Annealing this is the best "
    "feasible timetable found."
)
if optimization is not None and optimization.history:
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
    with st.expander("Optimization History"):
        step = max(1, len(history_df) // 500)
        chart_df = pd.concat(
            [history_df.iloc[::step], history_df.tail(1)]
        ).drop_duplicates(subset=["Iteration"])
        history_fig = px.line(
            chart_df,
            x="Iteration",
            y=["Current Cost", "Best-so-far Cost"],
        )
        st.plotly_chart(history_fig, width="stretch")
        st.dataframe(
            history_df.tail(100),
            width="stretch",
            hide_index=True,
        )

st.write("")
st.subheader("Examination Timetable")
timetable_df = timetable_dataframe(
    problem,
    run.timetable,
    algorithm=run.algorithm,
    configuration=configuration,
    validation_report=run.validation_report,
    evaluation_metrics=run.evaluation,
)
filter_col1, filter_col2, filter_col3 = st.columns(3)
dates = sorted(
    value for value in timetable_df["Date"].unique().tolist() if value
)
room_ids = sorted(
    {
        allocation.room_id
        for exam_allocations in run.timetable.allocations.values()
        for allocation in exam_allocations
    }
)
with filter_col1:
    selected_date = st.selectbox("Filter by date", ["All dates"] + dates)
with filter_col2:
    selected_room = st.selectbox("Filter by room", ["All rooms"] + room_ids)
with filter_col3:
    selected_grouping = st.selectbox(
        "Grouped view",
        ["None", "By cohort", "By section"],
    )
filtered = timetable_df.copy()
if selected_date != "All dates":
    filtered = filtered[filtered["Date"] == selected_date]
if selected_room != "All rooms":
    filtered = filtered[
        filtered["Rooms"].apply(
            lambda value: selected_room in [
                part.strip() for part in value.split(",") if part.strip()
            ]
        )
    ]
with st.container(border=True):
    st.caption(f"Displaying {len(filtered)} examination record(s).")
    if selected_grouping == "None":
        st.dataframe(filtered, width="stretch", hide_index=True)
    else:
        group_by = (
            "cohort" if selected_grouping == "By cohort" else "section"
        )
        groupings = build_timetable_groupings(problem, group_by)
        shown = 0
        for grouping in groupings:
            group_df = filtered[
                filtered["Exam ID"].isin(grouping.examination_ids)
            ]
            if group_df.empty:
                continue
            shown += 1
            with st.expander(
                f"{grouping.label} ({len(group_df)} record(s))",
                expanded=shown == 1,
            ):
                st.dataframe(group_df, width="stretch", hide_index=True)
        if shown == 0:
            st.info("No examination records match the active filters.")

st.write("")
st.subheader("Room Occupancy Timeline")
timeline_df = room_occupancy_dataframe(problem, run.timetable)
if timeline_df.empty:
    st.info(
        "No room occupancy exists for this timetable (for example, only "
        "zero-enrollment examinations were scheduled)."
    )
else:
    st.caption(
        "Actual dated examination intervals per room allocation, including "
        "usable-capacity context and overlapping examinations in the same "
        "room. Overlaps may be valid when the configured sharing policy "
        "allows them."
    )
    timeline_rooms = sorted(timeline_df["Room ID"].unique().tolist())
    selected_timeline_room = st.selectbox(
        "Filter timeline by room",
        ["All rooms"] + timeline_rooms,
        key="occupancy_timeline_room",
    )
    timeline_filtered = timeline_df
    if selected_timeline_room != "All rooms":
        timeline_filtered = timeline_df[
            timeline_df["Room ID"] == selected_timeline_room
        ]
    with st.container(border=True):
        if not timeline_filtered["Within usable capacity"].all():
            st.warning(
                "At least one room peak exceeds its usable capacity; inspect "
                "independent validation findings below."
            )
        st.dataframe(timeline_filtered, width="stretch", hide_index=True)

st.write("")
st.subheader("Independent Constraint Validation")
with st.container(border=True):
    st.write(
        f"Feasible: **{run.validation_report.feasible}** · "
        f"Policy status: **{run.validation_report.policy_status}** · "
        f"Checked examinations: **{run.validation_report.checked_examinations}** · "
        f"Checked allocations: **{run.validation_report.checked_allocations}**"
    )
    if run.validation_report.violations:
        st.dataframe(
            validation_violations_dataframe(run.validation_report),
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("No hard-constraint violations were found by the validator.")

st.write("")
st.subheader("Export Results")
with st.container(border=True):
    export_payload = build_timetable_export(
        problem,
        run.timetable,
        algorithm=run.algorithm,
        configuration=configuration,
        validation_report=run.validation_report,
        evaluation_metrics=run.evaluation,
    )
    timetable_csv = bytes_from_exporter(
        lambda path: export_timetable_csv(
            problem,
            run.timetable,
            path,
            algorithm=run.algorithm,
            configuration=configuration,
            validation_report=run.validation_report,
            evaluation_metrics=run.evaluation,
        ),
        "timetable.csv",
    )
    allocation_csv = bytes_from_exporter(
        lambda path: export_allocations_csv(
            problem,
            run.timetable,
            path,
            algorithm=run.algorithm,
            configuration=configuration,
            validation_report=run.validation_report,
        ),
        "allocations.csv",
    )
    evaluation_json = bytes_from_exporter(
        lambda path: export_evaluation_json(
            [run.evaluation.as_dict()],
            path,
            metadata={
                "algorithm": run.algorithm,
                "policy_status": run.validation_report.policy_status,
            },
        ),
        "evaluation.json",
    )
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.download_button(
            "Timetable JSON",
            data=json_bytes(export_payload),
            file_name="timetable.json",
            mime="application/json",
            width="stretch",
        )
    with col2:
        st.download_button(
            "Timetable CSV",
            data=timetable_csv,
            file_name="timetable.csv",
            mime="text/csv",
            width="stretch",
        )
    with col3:
        st.download_button(
            "Allocations CSV",
            data=allocation_csv,
            file_name="allocations.csv",
            mime="text/csv",
            width="stretch",
        )
    with col4:
        st.download_button(
            "Evaluation JSON",
            data=evaluation_json,
            file_name="evaluation.json",
            mime="application/json",
            width="stretch",
        )

st.divider()
st.caption("Examination Scheduler · Scheduling Results")
