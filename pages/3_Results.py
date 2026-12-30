import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from scheduler.data.exporter import (
    build_timetable_export,
    export_allocations_csv,
    export_evaluation_json,
    export_timetable_csv,
)
from scheduler.services import (
    SchedulingService,
    build_timetable_calendar_view,
)
from scheduler.ui.components.metric_card import MetricSpec, render_metric_grid
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.components.status_badge import render_status_badge
from scheduler.ui.components.timetable_calendar import (
    render_timetable_calendar,
)
from scheduler.ui.formatting import (
    bytes_from_exporter,
    json_bytes,
    peak_demand_caption,
    scheduling_status_style,
    timetable_dataframe,
)
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    get_latest_run,
    get_problem,
    set_latest_run,
)

render_page_header(
    eyebrow="Analysis",
    title="Timetable",
    description=(
        "Inspect the validated schedule by calendar, timeline, load map, "
        "agenda, or room board, and export the latest run."
    ),
    help_content=(
        "Run the configured scheduler from the action near the top of this "
        "page. Once a result is available, switch among calendar, timeline, "
        "load map, agenda, and room board views, then export the schedule."
    ),
)

dataset = get_dataset()
configuration = get_configuration()
problem = get_problem()
if dataset is None:
    st.warning(
        "Load a dataset before generating a timetable.",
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
        "Save a configuration before running the scheduling engine.",
        title="Configuration required",
    )
    st.page_link(
        "pages/2_Configuration.py",
        label="Go to Configuration",
        icon=":material/tune:",
    )
    st.stop()

with st.container(border=True):
    run_info, run_action = st.columns(
        [4, 1],
        vertical_alignment="center",
    )
    with run_info:
        st.markdown(f"**Configured run · {configuration.algorithm}**")
        annealing = (
            "Simulated Annealing enabled"
            if configuration.enable_simulated_annealing
            else "Simulated Annealing disabled"
        )
        st.caption(
            f"{annealing} · Capacity factor "
            f"{configuration.capacity_factor:.0%} · Saving a new "
            "configuration clears previous results."
        )
    with run_action:
        run_requested = st.button(
            "Run scheduling engine",
            icon=":material/play_arrow:",
            type="primary",
            width="stretch",
            key="timetable_run_scheduler",
        )

if run_requested:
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
    with st.container(border=True):
        st.markdown("**No timetable available yet**")
        st.write(
            "Run the configured scheduler to generate a timetable, then "
            "inspect it here by day, period, and room."
        )
        st.page_link(
            "pages/2_Configuration.py",
            label="Review configuration",
            icon=":material/tune:",
        )
    st.stop()

status_col, meta_col = st.columns([1, 3], vertical_alignment="center")
with status_col:
    render_status_badge(run.status)
with meta_col:
    st.caption(
        f"Effective algorithm: {run.algorithm} · "
        f"Runtime: {run.evaluation.execution_time_seconds:.3f} s · "
        f"Search nodes: {run.evaluation.search_nodes} · "
        f"SA iterations: {run.evaluation.iterations}"
    )

if not (run.ok and run.feasible):
    failure_message = (
        run.reason
        or "Independent validation did not establish feasibility."
    )
    if run.reason_code:
        failure_message += f" Reason code: {run.reason_code}."
    st.error(
        failure_message,
        title=f"{scheduling_status_style(run.status).label}: run needs attention",
    )
elif run.reason_code and (
    run.validation_report.has_unverified_policy or run.reason
):
    st.caption(f"Reason code: {run.reason_code}")
if run.validation_report.has_unverified_policy:
    st.warning(
        "Room-sharing policy is unverified. Examinations sharing a room "
        "remain unverified rather than proven infeasible.",
        title="Policy unverified",
    )

total_exams = len(dataset.examinations)
scheduled_exams = run.evaluation.scheduled_examinations
completion = scheduled_exams / total_exams if total_exams else 0.0
completion = max(0.0, min(1.0, completion))
metrics = [
    MetricSpec(
        "Examinations",
        total_exams,
        "Examinations in the loaded dataset.",
    ),
    MetricSpec(
        "Scheduled",
        scheduled_exams,
        "Examinations placed in the latest timetable.",
    ),
    MetricSpec(
        "Unscheduled",
        run.evaluation.unscheduled_examinations,
        "Examinations not placed in the latest timetable.",
    ),
    MetricSpec(
        "Completion",
        f"{completion:.0%}",
        "Scheduled examinations divided by total examinations.",
    ),
]
render_metric_grid(metrics)
if run.evaluation.zero_enrollment_examinations:
    st.info(
        "Zero-enrollment examinations remain schedulable with empty room "
        "allocations: "
        + ", ".join(run.evaluation.zero_enrollment_exam_ids)
        + ".",
        title="Zero-enrollment examinations",
    )

calendar_view = build_timetable_calendar_view(
    problem,
    run.timetable,
    capacity_factor=configuration.capacity_factor,
)
department_labels = {
    option.value: option.label for option in calendar_view.department_options
}
section_labels = {
    option.value: option.label for option in calendar_view.section_options
}
room_labels = {
    option.value: option.label for option in calendar_view.room_options
}


def _clear_timetable_filters() -> None:
    st.session_state["timetable_day"] = "all"
    st.session_state["timetable_departments"] = []
    st.session_state["timetable_years"] = []
    st.session_state["timetable_sections"] = []
    st.session_state["timetable_rooms"] = []
    st.session_state["timetable_show_unscheduled"] = True


_timetable_filter_count = sum(
    [
        st.session_state.get("timetable_day", "all") != "all",
        bool(st.session_state.get("timetable_departments")),
        bool(st.session_state.get("timetable_years")),
        bool(st.session_state.get("timetable_sections")),
        bool(st.session_state.get("timetable_rooms")),
        st.session_state.get("timetable_show_unscheduled", True) is False,
    ]
)
_filter_label = (
    f"Timetable filters · {_timetable_filter_count} active"
    if _timetable_filter_count
    else "Timetable filters"
)
with st.expander(
    _filter_label,
    expanded=bool(_timetable_filter_count),
    icon=":material/filter_alt:",
):
    st.caption(
        "Day and room filters apply to placed examinations. The unscheduled "
        "tray follows department, year, and section filters."
    )
    filter_row_one = st.columns(
        [1.15, 1.4, 1.0],
        vertical_alignment="bottom",
    )
    with filter_row_one[0]:
        day_options = ["all"] + [
            item.isoformat() for item in calendar_view.dates
        ]
        day_label_map = {
            "all": "All days",
            **{
                item.isoformat(): item.strftime("%a %d %b %Y")
                for item in calendar_view.dates
            },
        }
        selected_day_key = st.selectbox(
            "Day",
            day_options,
            format_func=lambda value: day_label_map.get(value, value),
            key="timetable_day",
        )
    with filter_row_one[1]:
        selected_departments = st.multiselect(
            "Departments",
            [option.value for option in calendar_view.department_options],
            format_func=lambda value: department_labels.get(value, value),
            placeholder="All departments",
            key="timetable_departments",
            help="Leave empty to include every department.",
        )
    with filter_row_one[2]:
        selected_years = st.multiselect(
            "Academic years",
            list(calendar_view.academic_years),
            placeholder="All years",
            key="timetable_years",
            help="Leave empty to include every academic year.",
        )

    filter_row_two = st.columns(
        [1.4, 1.4, 0.85],
        vertical_alignment="bottom",
    )
    with filter_row_two[0]:
        selected_sections = st.multiselect(
            "Sections",
            [option.value for option in calendar_view.section_options],
            format_func=lambda value: section_labels.get(value, value),
            placeholder="All sections",
            key="timetable_sections",
            help="Leave empty to include every section.",
        )
    with filter_row_two[1]:
        selected_rooms = st.multiselect(
            "Rooms",
            [option.value for option in calendar_view.room_options],
            format_func=lambda value: room_labels.get(value, value),
            placeholder="All rooms",
            key="timetable_rooms",
            help="Leave empty to include every room.",
        )
    with filter_row_two[2]:
        show_unscheduled = st.toggle(
            "Show unscheduled",
            value=True,
            key="timetable_show_unscheduled",
            help="Show examinations that have no resolved placement.",
        )

selected_date = (
    None
    if selected_day_key == "all"
    else date.fromisoformat(selected_day_key)
)
selected_department_set = set(selected_departments)
selected_year_set = set(selected_years)
selected_section_set = set(selected_sections)
selected_room_set = set(selected_rooms)


def _matches_cohort(event) -> bool:
    if (
        selected_department_set
        and event.department_id not in selected_department_set
    ):
        return False
    if selected_year_set and event.academic_year not in selected_year_set:
        return False
    if selected_section_set and not (
        selected_section_set.intersection(event.section_ids)
    ):
        return False
    return True


visible_events = tuple(
    event
    for event in calendar_view.events
    if _matches_cohort(event)
    and (selected_date is None or event.date == selected_date)
    and (
        not selected_room_set
        or any(room.room_id in selected_room_set for room in event.rooms)
    )
)
visible_unscheduled = (
    tuple(
        event
        for event in calendar_view.unscheduled
        if _matches_cohort(event)
    )
    if show_unscheduled
    else ()
)
visible_room_entries = tuple(
    entry
    for entry in calendar_view.room_entries
    if not selected_room_set or entry.room_id in selected_room_set
)

active_filters = []
if selected_date is not None:
    active_filters.append(selected_date.strftime("%d %b %Y"))
if selected_departments:
    active_filters.append(f"{len(selected_departments)} dept")
if selected_years:
    active_filters.append(f"{len(selected_years)} year")
if selected_sections:
    active_filters.append(f"{len(selected_sections)} section")
if selected_rooms:
    active_filters.append(f"{len(selected_rooms)} room")
if not show_unscheduled:
    active_filters.append("unscheduled hidden")

summary_col, clear_col = st.columns(
    [4, 1],
    vertical_alignment="center",
)
with summary_col:
    summary = (
        f"Showing **{len(visible_events)}** of "
        f"**{len(calendar_view.events)}** scheduled examinations · "
        f"**{len(visible_unscheduled)}** unscheduled"
    )
    if active_filters:
        summary += f" · {' · '.join(active_filters)}"
    st.caption(summary)
with clear_col:
    has_active_filters = bool(active_filters)
    st.button(
        "Clear filters",
        icon=":material/filter_alt_off:",
        width="stretch",
        key="timetable_clear_filters",
        disabled=not has_active_filters,
        on_click=_clear_timetable_filters,
    )

focus_room_id = (
    selected_rooms[0] if len(selected_rooms) == 1 else None
)
if calendar_view.peak_demand is not None:
    st.caption(peak_demand_caption(calendar_view.peak_demand))
render_timetable_calendar(
    calendar_view,
    events=visible_events,
    unscheduled=visible_unscheduled,
    room_entries=visible_room_entries,
    focus_date=selected_date,
    focus_room_id=focus_room_id,
    key="timetable_calendar",
)

visible_exam_ids = {
    event.examination_id for event in (*visible_events, *visible_unscheduled)
}
timetable_df = timetable_dataframe(
    problem,
    run.timetable,
    algorithm=run.algorithm,
    configuration=configuration,
    validation_report=run.validation_report,
    evaluation_metrics=run.evaluation,
)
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
filtered_table = timetable_df[
    timetable_df["Exam ID"].isin(visible_exam_ids)
][display_columns].sort_values(["Date", "Start", "Examination"])
with st.expander("Read-only schedule table", icon=":material/table_view:"):
    if filtered_table.empty:
        st.info("No examination records match the active filters.")
    else:
        st.dataframe(
            filtered_table,
            width="stretch",
            hide_index=True,
            alt="Filtered examination timetable with dates, periods, rooms, and status.",
            column_config={
                "Examination": st.column_config.TextColumn(
                    "Examination",
                    pinned=True,
                ),
                "Students": st.column_config.NumberColumn(
                    "Students",
                    format="%d",
                ),
                "Sections": st.column_config.TextColumn(
                    "Sections",
                    width="large",
                ),
                "Rooms": st.column_config.TextColumn(
                    "Rooms",
                    width="medium",
                ),
            },
        )

st.subheader("Independent validation", icon=":material/fact_check:")
report = run.validation_report
validation_col, validation_action = st.columns(
    [4, 1],
    vertical_alignment="center",
)
with validation_col:
    if report.violations:
        st.caption(
            f"**{len(report.violations)} violation(s)** across "
            f"**{report.checked_examinations}** examinations and "
            f"**{report.checked_allocations}** allocations."
        )
    else:
        st.caption(
            "**Passed** · No hard-constraint violations across "
            f"**{report.checked_examinations}** examinations and "
            f"**{report.checked_allocations}** allocations."
        )
with validation_action:
    st.page_link(
        "pages/5_Run_Metrics.py",
        label="Open run metrics",
        icon=":material/fact_check:",
    )

EXPORT_BUNDLE_KEY = "_timetable_export_bundle"


def _export_bundle(problem, configuration, run) -> dict[str, bytes]:
    cached = st.session_state.get(EXPORT_BUNDLE_KEY)
    if (
        cached is not None
        and cached["run"] is run
        and cached["problem"] is problem
        and cached["configuration"] is configuration
    ):
        return cached["files"]
    export_payload = build_timetable_export(
        problem,
        run.timetable,
        algorithm=run.algorithm,
        configuration=configuration,
        validation_report=run.validation_report,
        evaluation_metrics=run.evaluation,
    )
    files = {
        "timetable_json": json_bytes(export_payload),
        "timetable_csv": bytes_from_exporter(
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
        ),
        "allocation_csv": bytes_from_exporter(
            lambda path: export_allocations_csv(
                problem,
                run.timetable,
                path,
                algorithm=run.algorithm,
                configuration=configuration,
                validation_report=run.validation_report,
            ),
            "allocations.csv",
        ),
        "evaluation_json": bytes_from_exporter(
            lambda path: export_evaluation_json(
                [run.evaluation.as_dict()],
                path,
                metadata={
                    "algorithm": run.algorithm,
                    "policy_status": run.validation_report.policy_status,
                },
            ),
            "evaluation.json",
        ),
    }
    st.session_state[EXPORT_BUNDLE_KEY] = {
        "run": run,
        "problem": problem,
        "configuration": configuration,
        "files": files,
    }
    return files


st.subheader("Export results", icon=":material/download:")
st.caption(
    "Download the latest timetable, room allocations, and evaluation metadata."
)
with st.container():
    export_files = _export_bundle(problem, configuration, run)
    export_columns = st.columns(4)
    with export_columns[0]:
        st.download_button(
            "Timetable JSON",
            data=export_files["timetable_json"],
            file_name="timetable.json",
            mime="application/json",
            width="stretch",
        )
    with export_columns[1]:
        st.download_button(
            "Timetable CSV",
            data=export_files["timetable_csv"],
            file_name="timetable.csv",
            mime="text/csv",
            width="stretch",
        )
    with export_columns[2]:
        st.download_button(
            "Allocations CSV",
            data=export_files["allocation_csv"],
            file_name="allocations.csv",
            mime="text/csv",
            width="stretch",
        )
    with export_columns[3]:
        st.download_button(
            "Evaluation JSON",
            data=export_files["evaluation_json"],
            file_name="evaluation.json",
            mime="application/json",
            width="stretch",
        )
