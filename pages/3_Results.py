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

st.title("Scheduling results", icon=":material/calendar_month:")
st.caption(
    "Run the configured scheduler, inspect the timetable, review independent "
    "validation, and export the results."
)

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
        if st.button(
            "Run scheduling engine",
            icon=":material/play_arrow:",
            type="primary",
            width="stretch",
        ):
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
st.subheader("Scheduling overview", icon=":material/insights:")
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
st.subheader("Objective and optimization", icon=":material/tune:")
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

st.subheader("Examination timetable", icon=":material/calendar_view_week:")
st.caption(
    "Start with the agenda for the operational view. Select any examination "
    "in the complete table to open its cohort, section, room, and timing brief."
)
timetable_df = timetable_dataframe(
    problem,
    run.timetable,
    algorithm=run.algorithm,
    configuration=configuration,
    validation_report=run.validation_report,
    evaluation_metrics=run.evaluation,
)
dates = sorted(
    value for value in timetable_df["Date"].unique().tolist() if value
)
departments = sorted(
    value for value in timetable_df["Department"].unique().tolist() if value
)
years = sorted(timetable_df["Year"].dropna().unique().tolist())
sections = sorted(
    {
        section.strip()
        for value in timetable_df["Sections"].dropna()
        for section in str(value).split(",")
        if section.strip()
    }
)
room_ids = sorted(
    {
        allocation.room_id
        for exam_allocations in run.timetable.allocations.values()
        for allocation in exam_allocations
    }
)
with st.container(border=True):
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        selected_date = st.selectbox("Exam day", ["All days"] + dates)
        selected_department = st.selectbox(
            "Department", ["All departments"] + departments
        )
    with filter_col2:
        selected_year = st.selectbox("Academic year", ["All years"] + years)
        selected_section = st.selectbox("Section", ["All sections"] + sections)
    with filter_col3:
        selected_room = st.selectbox("Room", ["All rooms"] + room_ids)
        scheduled_only = st.toggle("Scheduled examinations only", value=True)

filtered = timetable_df.copy()
if selected_date != "All days":
    filtered = filtered[filtered["Date"] == selected_date]
if selected_department != "All departments":
    filtered = filtered[filtered["Department"] == selected_department]
if selected_year != "All years":
    filtered = filtered[filtered["Year"] == selected_year]
if selected_section != "All sections":
    filtered = filtered[
        filtered["Sections"].apply(
            lambda value: selected_section
            in [part.strip() for part in str(value).split(",")]
        )
    ]
if selected_room != "All rooms":
    filtered = filtered[
        filtered["Rooms"].apply(
            lambda value: selected_room
            in [part.strip() for part in value.split(",") if part.strip()]
        )
    ]
if scheduled_only:
    filtered = filtered[filtered["Status"] == "Scheduled"]

active_filters = []
if selected_date != "All days":
    active_filters.append(selected_date)
if selected_department != "All departments":
    active_filters.append(selected_department)
if selected_year != "All years":
    active_filters.append(f"Year {selected_year}")
if selected_section != "All sections":
    active_filters.append(f"Section {selected_section}")
if selected_room != "All rooms":
    active_filters.append(f"Room {selected_room}")
st.caption(
    f"Showing **{len(filtered)}** of **{len(timetable_df)}** examinations"
    + (f" · {' · '.join(active_filters)}" if active_filters else " · all schedule data")
)

agenda_tab, workload_tab, table_tab = st.tabs(
    [
        ":material/view_agenda: Daily agenda",
        ":material/calendar_view_month: Day workload",
        ":material/table_view: Complete schedule",
    ]
)

with agenda_tab:
    st.caption(
        "Chronological schedule grouped by day and time period—best for seeing what happens each morning and afternoon."
    )
    if filtered.empty:
        st.info("No examination records match the active filters.")
    else:
        agenda_dates = sorted(
            value for value in filtered["Date"].unique().tolist() if value
        )
        for day in agenda_dates:
            day_df = filtered[filtered["Date"] == day].sort_values(
                ["Start", "End", "Exam ID"]
            )
            day_rooms = {
                part.strip()
                for value in day_df["Rooms"]
                for part in str(value).split(",")
                if part.strip()
            }
            day_students = int(day_df["Students"].sum())
            period_counts = day_df.groupby(["Start", "End"]).size()
            busiest_period = (
                f"{period_counts.idxmax()[0]}–{period_counts.idxmax()[1]}"
                if not period_counts.empty
                else "—"
            )
            st.markdown(f"### {day}")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Exams", len(day_df), border=True)
            m2.metric("Total Students", day_students, border=True)
            m3.metric("Rooms Occupied", len(day_rooms), border=True)
            m4.metric("Busiest Period", busiest_period, border=True)

            morning_count = int(
                (pd.to_datetime(day_df["Start"], errors="coerce").dt.hour < 12).sum()
            )
            afternoon_count = len(day_df) - morning_count
            st.caption(
                f"Morning (<12:00): **{morning_count}** exam(s) · "
                f"Afternoon (>=12:00): **{afternoon_count}** exam(s)"
            )

            for (start_t, end_t), slot_df in day_df.groupby(
                ["Start", "End"], sort=True
            ):
                count_label = (
                    "1 examination"
                    if len(slot_df) == 1
                    else f"{len(slot_df)} simultaneous exams"
                )
                st.markdown(f"**{start_t} – {end_t}** · {count_label}")
                cols = st.columns(min(3, len(slot_df)))
                for idx, (_, row) in enumerate(slot_df.iterrows()):
                    with cols[idx % len(cols)]:
                        with st.container(border=True):
                            st.markdown(f"**{row['Examination']}**")
                            st.caption(
                                f"{row['Exam ID']} · {row['Students']} students"
                            )
                            st.caption(
                                f"{row['Cohort']} · Sections: {row['Sections'] or '—'}"
                            )
                            st.write(f"Rooms: {row['Rooms'] or '—'}")

with workload_tab:
    st.caption(
        "Multi-day summary of exam counts, student load, and rooms used—best for spotting busy or empty days."
    )
    if filtered.empty:
        st.info("No examination records match the active filters.")
    else:
        cal_rows = []
        for day, day_df in filtered.groupby("Date", sort=True):
            day_rooms = {
                part.strip()
                for value in day_df["Rooms"]
                for part in str(value).split(",")
                if part.strip()
            }
            morning_c = int(
                (pd.to_datetime(day_df["Start"], errors="coerce").dt.hour < 12).sum()
            )
            afternoon_c = len(day_df) - morning_c
            cal_rows.append(
                {
                    "Date": day,
                    "Exams": len(day_df),
                    "Morning": morning_c,
                    "Afternoon": afternoon_c,
                    "Total Students": int(day_df["Students"].sum()),
                    "Rooms Used": len(day_rooms),
                }
            )
        workload_df = pd.DataFrame(cal_rows)
        st.dataframe(
            workload_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Exams": st.column_config.NumberColumn("Exams", format="%d"),
                "Morning": st.column_config.NumberColumn("Morning", format="%d"),
                "Afternoon": st.column_config.NumberColumn("Afternoon", format="%d"),
                "Total Students": st.column_config.NumberColumn("Students", format="%d"),
                "Rooms Used": st.column_config.NumberColumn("Rooms", format="%d"),
            },
        )

with table_tab:
    st.caption("Select one row to inspect the examination brief below. Sort any column to audit the schedule.")
    display_columns = [
        "Date",
        "Start",
        "End",
        "Exam ID",
        "Examination",
        "Department",
        "Year",
        "Sections",
        "Rooms",
        "Students",
        "Status",
    ]
    schedule_event = st.dataframe(
        filtered[display_columns].sort_values(["Date", "Start", "Examination"]),
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="timetable_selection",
        column_config={
            "Examination": st.column_config.TextColumn("Examination", pinned=True),
            "Students": st.column_config.NumberColumn("Students", format="%d"),
            "Sections": st.column_config.TextColumn("Sections", width="large"),
            "Rooms": st.column_config.TextColumn("Rooms", width="medium"),
        },
    )
    if schedule_event.selection.rows:
        selected_exam = (
            filtered[display_columns]
            .sort_values(["Date", "Start", "Examination"])
            .iloc[schedule_event.selection.rows[0]]
        )
        st.subheader("Selected examination", icon=":material/fact_check:")
        with st.container(border=True):
            detail_a, detail_b, detail_c = st.columns(3)
            detail_a.metric(
                "When",
                f"{selected_exam['Date']} · "
                f"{selected_exam['Start']}–{selected_exam['End']}",
            )
            detail_b.metric(
                "Cohort",
                f"{selected_exam['Department']} · Year {selected_exam['Year']}",
            )
            detail_c.metric("Attendance", int(selected_exam["Students"]))
            st.markdown(
                f"**{selected_exam['Examination']}** · `{selected_exam['Exam ID']}`"
            )
            st.write(
                f"**Sections:** "
                f"{selected_exam['Sections'] or 'No enrolled sections'}"
            )
            st.write(
                f"**Rooms:** "
                f"{selected_exam['Rooms'] or 'No room allocation required'}"
            )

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
