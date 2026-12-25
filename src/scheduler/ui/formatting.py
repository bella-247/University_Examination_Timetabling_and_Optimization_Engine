import json
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable

import pandas as pd

from scheduler.data.exporter import build_timetable_export
from scheduler.services.presentation_service import (
    PeakDemandSummary,
    StudentLoadSummary,
    build_cohort_membership_views,
    build_exam_section_map,
    build_room_occupancy_timeline,
    build_section_membership_views,
    build_time_period_status_views,
    examination_cohort_label,
)


@dataclass(frozen=True)
class StatusStyle:
    label: str
    tone: str


_SCHEDULING_STATUS_STYLES = {
    "SCHEDULED": ("Scheduled", "green"),
    "INFEASIBLE": ("Infeasible", "red"),
    "HEURISTIC_FAILURE": ("Heuristic failure", "red"),
    "SEARCH_LIMIT_REACHED": ("Search limit reached", "orange"),
    "POLICY_UNVERIFIED": ("Policy unverified", "orange"),
    "INVALID_INPUT": ("Invalid input", "red"),
    "ERROR": ("Error", "red"),
}

_POLICY_STATUS_STYLES = {
    "ALLOWED": ("Allowed", "green"),
    "VERIFIED": ("Verified", "green"),
    "UNVERIFIED": ("Unverified", "orange"),
    "UNVERIFIABLE": ("Unverifiable", "orange"),
    "DENIED": ("Denied", "red"),
    "NOT_REQUIRED": ("No room sharing", "gray"),
}


def _status_code(status: Any) -> str:
    code = getattr(status, "value", status)
    return str(code).strip() if code is not None else ""


def scheduling_status_style(status: Any) -> StatusStyle:
    code = _status_code(status)
    label, tone = _SCHEDULING_STATUS_STYLES.get(
        code.upper(),
        (code.replace("_", " ").title() or "Unknown", "gray"),
    )
    return StatusStyle(label=label, tone=tone)


def policy_status_style(status: Any) -> StatusStyle:
    code = _status_code(status)
    label, tone = _POLICY_STATUS_STYLES.get(
        code.upper(),
        (code.replace("_", " ").title() or "Unknown", "gray"),
    )
    return StatusStyle(label=label, tone=tone)


def peak_demand_caption(peak: PeakDemandSummary) -> str:
    return (
        f"Peak: **{peak.date.strftime('%a %d %b')}** · "
        f"**{peak.period_name}** · "
        f"{peak.student_count} / {peak.usable_capacity} usable seats "
        f"({peak.utilization_ratio:.0%})"
    )


def student_load_caption(summary: StudentLoadSummary) -> str:
    return (
        f"Student load: **{summary.average_exams_per_active_day:.2f}** avg "
        "exams per active student-day · "
        f"**{summary.max_exams_per_student_per_day}** max exams for one "
        "student in a day · "
        f"**{summary.back_to_back_pairs}** same-day consecutive pair(s)"
    )


def optimization_history_dataframe(optimization_result: Any) -> pd.DataFrame:
    columns = [
        "Iteration",
        "Current Cost",
        "Best-so-far Cost",
        "Temperature",
        "Event",
        "Move Type",
        "Accepted Moves",
        "Rejected Infeasible",
    ]
    history = getattr(optimization_result, "history", ()) or ()
    if not history:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(
        [
            {
                "Iteration": entry.iteration,
                "Current Cost": entry.current_cost,
                "Best-so-far Cost": entry.best_cost,
                "Temperature": entry.temperature,
                "Event": entry.event,
                "Move Type": entry.move_type or "",
                "Accepted Moves": entry.accepted_moves,
                "Rejected Infeasible": entry.rejected_infeasible_candidates,
            }
            for entry in history
        ],
        columns=columns,
    )


def bytes_from_exporter(
    exporter: Callable[[Path], Path],
    filename: str,
) -> bytes:
    with TemporaryDirectory() as directory:
        path = exporter(Path(directory) / filename)
        return path.read_bytes()


def timetable_dataframe(
    problem,
    timetable,
    *,
    algorithm: str = "",
    configuration: Any = None,
    sharing_policy: Any = None,
    validation_report: Any = None,
    evaluation_metrics: Any = None,
) -> pd.DataFrame:
    payload = build_timetable_export(
        problem,
        timetable,
        algorithm=algorithm,
        configuration=configuration,
        sharing_policy=sharing_policy,
        validation_report=validation_report,
        evaluation_metrics=evaluation_metrics,
    )
    timeslots = {
        item["timeslot_id"]: item for item in payload["resolved_timeslots"]
    }
    intervals = {
        item["exam_id"]: item
        for item in payload["resolved_exam_intervals"]
    }
    allocations = payload["allocations"]
    section_map = build_exam_section_map(problem)
    rows = []
    for examination in sorted(
        problem.dataset.examinations,
        key=lambda item: item.id,
    ):
        timeslot_id = timetable.assignments.get(examination.id)
        interval = intervals.get(examination.id, {})
        slot = timeslots.get(timeslot_id, {}) if timeslot_id else {}
        exam_allocations = allocations.get(examination.id, [])
        rows.append(
            {
                "Exam ID": examination.id,
                "Examination": examination.name,
                "Department": examination.department_id,
                "Year": examination.academic_year,
                "Cohort": examination_cohort_label(
                    examination.department_id,
                    examination.academic_year,
                ),
                "Sections": ", ".join(
                    section_map.get(examination.id, ())
                ),
                "Date": interval.get("date", ""),
                "Period": slot.get("period_name", ""),
                "Start": interval.get("start_at", ""),
                "End": interval.get("end_at", ""),
                "Timeslot": timeslot_id or "",
                "Rooms": ", ".join(
                    item["room_id"] for item in exam_allocations
                ),
                "Students": sum(
                    item["student_count"] for item in exam_allocations
                ),
                "Status": (
                    "Scheduled"
                    if examination.id in timetable.assignments
                    else "Unscheduled"
                ),
            }
        )
    return pd.DataFrame(rows)


def validation_violations_dataframe(report) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Code": violation.code,
                "Message": violation.message,
                "Entities": ", ".join(
                    str(entity) for entity in violation.entities
                ),
                "Unverified Policy": violation.unverified,
            }
            for violation in report.violations
        ]
    )


def evaluation_row(metrics) -> dict[str, Any]:
    return {
        "Algorithm": metrics.algorithm,
        "Status": metrics.status.value,
        "Feasible": metrics.feasible,
        "Validation Passed": metrics.validation_passed,
        "Policy Status": metrics.policy_status,
        "Hard Violations": metrics.hard_violation_count,
        "Scheduled": metrics.scheduled_examinations,
        "Unscheduled": metrics.unscheduled_examinations,
        "Zero Enrollment": metrics.zero_enrollment_examinations,
        "Objective Total": metrics.objective_total,
        "Fairness": metrics.fairness,
        "Utilization Cost": metrics.utilization,
        "Fragmentation": metrics.fragmentation,
        "Convenience": metrics.convenience,
        "Compactness": metrics.compactness,
        "Room Utilization (%)": metrics.room_utilization_ratio * 100.0,
        "Rooms Used": metrics.rooms_used,
        "Timeslots Used": metrics.timeslots_used,
        "Student Gap Mean (min)": metrics.student_gaps.mean_gap_minutes,
        "Student Gap Max (min)": metrics.student_gaps.max_gap_minutes,
        "Iterations": metrics.iterations,
        "Search Nodes": metrics.search_nodes,
        "Allocation Calls": metrics.allocation_calls,
        "Runtime (s)": metrics.execution_time_seconds,
        "Initial Objective": metrics.initial_objective_total,
        "Final Objective": metrics.final_objective_total,
        "Improvement (%)": metrics.improvement_percentage,
    }


def json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def cohort_membership_dataframe(dataset) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Cohort": f"{view.cohort_key[0]} · Year {view.cohort_key[1]}",
                "Department": view.department_id,
                "Academic year": view.academic_year,
                "Sections": ", ".join(view.section_ids),
                "Students": len(view.student_ids),
                "Examinations": ", ".join(view.examination_ids),
            }
            for view in build_cohort_membership_views(dataset)
        ]
    )


def section_membership_dataframe(dataset) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Section ID": view.section_id,
                "Section name": view.section_name,
                "Department": view.department_id,
                "Academic year": view.academic_year,
                "Students": len(view.student_ids),
                "Examinations": ", ".join(view.examination_ids),
            }
            for view in build_section_membership_views(dataset)
        ]
    )


def time_period_status_dataframe(dataset) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Period ID": view.period_id,
                "Period name": view.period_name,
                "Start": time.fromisoformat(view.start_time).strftime("%H:%M"),
                "End": time.fromisoformat(view.end_time).strftime("%H:%M"),
                "Referenced": view.referenced,
                "Immutable": view.immutable,
                "Status": (
                    "Immutable (referenced)"
                    if view.referenced and view.immutable
                    else "Unreferenced"
                ),
                "Resolved intervals": view.resolved_interval_count,
                "Timeslots": ", ".join(view.timeslot_ids),
                "Earliest resolved start": (
                    view.earliest_start.strftime("%Y-%m-%d %H:%M")
                    if view.earliest_start is not None
                    else ""
                ),
                "Latest resolved end": (
                    view.latest_end.strftime("%Y-%m-%d %H:%M")
                    if view.latest_end is not None
                    else ""
                ),
            }
            for view in build_time_period_status_views(dataset)
        ]
    )


def room_occupancy_dataframe(problem, timetable) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Room ID": entry.room_id,
                "Room name": entry.room_name,
                "Date": entry.date.isoformat(),
                "Start": entry.start_at.strftime("%H:%M"),
                "End": entry.end_at.strftime("%H:%M"),
                "Timeslot": entry.timeslot_id,
                "Exam ID": entry.examination_id,
                "Examination": entry.examination_name,
                "Students": entry.student_count,
                "Usable capacity": entry.usable_capacity,
                "Room peak students": entry.room_peak_students,
                "Overlapping exams": ", ".join(
                    entry.overlapping_examination_ids
                ),
                "Within usable capacity": entry.within_usable_capacity,
            }
            for entry in build_room_occupancy_timeline(problem, timetable)
        ]
    )
