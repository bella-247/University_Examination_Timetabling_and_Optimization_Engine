import csv
import json
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from scheduler.domain.dataset import Dataset

if TYPE_CHECKING:
    from scheduler.domain.policies import RoomSharingPolicy
    from scheduler.domain.timetable import Timetable
    from scheduler.preparation.problem_builder import SchedulingProblem


def _json_ready(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "as_dict"):
        return value.as_dict()
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, Mapping):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json_ready(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat()
    if hasattr(value, "value") and isinstance(getattr(value, "value"), (str, int, float, bool)):
        return value.value
    return value


def _metadata_from_configuration(configuration: Any) -> dict[str, Any]:
    if configuration is None:
        return {}
    if hasattr(configuration, "to_dict"):
        return _json_ready(configuration.to_dict())
    if isinstance(configuration, Mapping):
        return _json_ready(configuration)
    return _json_ready(configuration)


def _validation_payload(validation_report: Any) -> dict[str, Any]:
    if validation_report is None:
        return {
            "status": "NOT_VALIDATED",
            "feasible": None,
            "policy_status": "NOT_VALIDATED",
            "hard_violation_count": None,
            "violations": [],
        }
    violations = getattr(validation_report, "violations", ())
    return {
        "status": "VALID" if getattr(validation_report, "feasible", False) else "INVALID",
        "feasible": bool(getattr(validation_report, "feasible", False)),
        "policy_status": getattr(validation_report, "policy_status", "UNKNOWN"),
        "checked_examinations": getattr(
            validation_report, "checked_examinations", None
        ),
        "checked_allocations": getattr(
            validation_report, "checked_allocations", None
        ),
        "checked_policy_cases": getattr(
            validation_report, "checked_policy_cases", None
        ),
        "hard_violation_count": len(violations),
        "violations": [
            {
                "code": violation.code,
                "message": violation.message,
                "entities": list(violation.entities),
                "unverified": violation.unverified,
                "policy_name": violation.policy_name,
            }
            for violation in violations
        ],
    }


def _objective_payload(objective_config: Any) -> dict[str, Any] | None:
    if objective_config is None:
        return None
    weights = getattr(objective_config, "weights", None)
    return {
        "weights": {
            "fairness": getattr(weights, "fairness", None),
            "utilization": getattr(weights, "utilization", None),
            "fragmentation": getattr(weights, "fragmentation", None),
            "convenience": getattr(weights, "convenience", None),
            "compactness": getattr(weights, "compactness", None),
        },
        "fairness_round_unit": getattr(
            objective_config, "fairness_round_unit", None
        ),
        "max_exams_per_student_per_day": getattr(
            objective_config, "max_exams_per_student_per_day", None
        ),
        "same_day_gap_threshold_minutes": getattr(
            objective_config, "same_day_gap_threshold_minutes", None
        ),
        "convenience_load_weight": getattr(
            objective_config, "convenience_load_weight", None
        ),
        "convenience_gap_weight": getattr(
            objective_config, "convenience_gap_weight", None
        ),
        "compactness_day_weight": getattr(
            objective_config, "compactness_day_weight", None
        ),
        "compactness_span_weight": getattr(
            objective_config, "compactness_span_weight", None
        ),
    }


def _resolved_timeslots(dataset: Dataset) -> list[dict[str, Any]]:
    periods = {period.id: period for period in dataset.time_periods}
    resolved: list[dict[str, Any]] = []
    for timeslot in dataset.timeslots:
        period = periods.get(timeslot.period_id)
        if period is None:
            continue
        start_at = datetime.combine(timeslot.date, period.start_time)
        end_at = datetime.combine(timeslot.date, period.end_time)
        resolved.append(
            {
                "timeslot_id": timeslot.id,
                "date": timeslot.date.isoformat(),
                "period_id": timeslot.period_id,
                "period_name": period.name,
                "period_start_time": period.start_time.isoformat(),
                "period_end_time": period.end_time.isoformat(),
                "start_at": start_at.isoformat(),
                "end_at": end_at.isoformat(),
                "duration_minutes": int(
                    (end_at - start_at).total_seconds() // 60
                ),
            }
        )
    resolved.sort(key=lambda item: (item["start_at"], item["end_at"], item["timeslot_id"]))
    return resolved


def _resolved_exam_intervals(
    problem: "SchedulingProblem",
    timetable: "Timetable",
) -> list[dict[str, Any]]:
    periods = {period.id: period for period in problem.dataset.time_periods}
    timeslots = {
        timeslot.id: timeslot for timeslot in problem.dataset.timeslots
    }
    examinations = {
        examination.id: examination
        for examination in problem.dataset.examinations
    }
    resolved: list[dict[str, Any]] = []
    for exam_id in sorted(timetable.assignments):
        examination = examinations.get(exam_id)
        timeslot_id = timetable.assignments[exam_id]
        timeslot = timeslots.get(timeslot_id)
        if examination is None or timeslot is None:
            continue
        period = periods.get(timeslot.period_id)
        if period is None:
            continue
        start_at = datetime.combine(timeslot.date, period.start_time)
        from datetime import timedelta

        end_at = start_at + timedelta(minutes=examination.duration_minutes)
        resolved.append(
            {
                "exam_id": exam_id,
                "exam_name": examination.name,
                "timeslot_id": timeslot_id,
                "date": timeslot.date.isoformat(),
                "period_id": period.id,
                "start_at": start_at.isoformat(),
                "end_at": end_at.isoformat(),
                "duration_minutes": examination.duration_minutes,
            }
        )
    return resolved


def build_timetable_export(
    problem: "SchedulingProblem",
    timetable: "Timetable",
    *,
    algorithm: str = "",
    configuration: Any = None,
    sharing_policy: "RoomSharingPolicy | None" = None,
    validation_report: Any = None,
    evaluation_metrics: Any = None,
    objective_config: Any = None,
    extra_metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    policy_name = (
        getattr(sharing_policy, "name", None)
        if sharing_policy is not None
        else None
    )
    if policy_name is None:
        policy_name = getattr(
            getattr(configuration, "room_sharing", None),
            "policy_name",
            None,
        )
    policy_status = (
        getattr(validation_report, "policy_status", "NOT_VALIDATED")
        if validation_report is not None
        else "NOT_VALIDATED"
    )
    metadata: dict[str, Any] = {
        "algorithm": algorithm,
        "policy_name": policy_name or "unconfigured",
        "policy_status": policy_status,
        "configuration": _metadata_from_configuration(configuration),
        "objective_config": _objective_payload(objective_config),
        "validation": _validation_payload(validation_report),
    }
    if evaluation_metrics is not None:
        metadata["evaluation"] = _json_ready(evaluation_metrics)
    if extra_metadata:
        metadata["extra"] = _json_ready(extra_metadata)
    allocations_payload = {}
    for exam_id in sorted(timetable.allocations):
        allocations_payload[exam_id] = [
            {
                "room_id": allocation.room_id,
                "student_ids": list(allocation.student_ids),
                "student_count": allocation.student_count,
            }
            for allocation in sorted(
                timetable.allocations[exam_id],
                key=lambda item: (item.room_id, item.student_ids),
            )
        ]
    return _json_ready(
        {
            "schema_version": "1.0",
            "metadata": metadata,
            "timetable_status": timetable.status.value,
            "assignments": {
                exam_id: timetable.assignments[exam_id]
                for exam_id in sorted(timetable.assignments)
            },
            "allocations": allocations_payload,
            "resolved_timeslots": _resolved_timeslots(problem.dataset),
            "resolved_exam_intervals": _resolved_exam_intervals(
                problem,
                timetable,
            ),
        }
    )


def export_dataset(
    dataset: Dataset,
    file_path: str | Path,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dataset.model_dump(mode="json")
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
    return path


def export_timetable_json(
    problem: "SchedulingProblem",
    timetable: "Timetable",
    file_path: str | Path,
    *,
    algorithm: str = "",
    configuration: Any = None,
    sharing_policy: "RoomSharingPolicy | None" = None,
    validation_report: Any = None,
    evaluation_metrics: Any = None,
    objective_config: Any = None,
    extra_metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_timetable_export(
        problem,
        timetable,
        algorithm=algorithm,
        configuration=configuration,
        sharing_policy=sharing_policy,
        validation_report=validation_report,
        evaluation_metrics=evaluation_metrics,
        objective_config=objective_config,
        extra_metadata=extra_metadata,
    )
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4, ensure_ascii=False)
    return path


def export_timetable_csv(
    problem: "SchedulingProblem",
    timetable: "Timetable",
    file_path: str | Path,
    *,
    algorithm: str = "",
    configuration: Any = None,
    sharing_policy: "RoomSharingPolicy | None" = None,
    validation_report: Any = None,
    evaluation_metrics: Any = None,
    objective_config: Any = None,
    extra_metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_timetable_export(
        problem,
        timetable,
        algorithm=algorithm,
        configuration=configuration,
        sharing_policy=sharing_policy,
        validation_report=validation_report,
        evaluation_metrics=evaluation_metrics,
        objective_config=objective_config,
        extra_metadata=extra_metadata,
    )
    metadata = payload["metadata"]
    slots = {
        item["timeslot_id"]: item for item in payload["resolved_timeslots"]
    }
    intervals = {
        item["exam_id"]: item
        for item in payload["resolved_exam_intervals"]
    }
    fieldnames = [
        "algorithm",
        "timetable_status",
        "policy_name",
        "policy_status",
        "configuration_json",
        "exam_id",
        "exam_name",
        "department_id",
        "academic_year",
        "timeslot_id",
        "date",
        "period_id",
        "period_start_time",
        "period_end_time",
        "timeslot_start_at",
        "timeslot_end_at",
        "exam_start_at",
        "exam_end_at",
        "duration_minutes",
        "room_ids",
        "allocation_count",
        "student_count",
        "student_ids",
        "objective_total",
        "validation_feasible",
        "hard_violation_count",
    ]
    evaluation_payload = metadata.get("evaluation") or {}
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for examination in sorted(
            problem.dataset.examinations,
            key=lambda item: item.id,
        ):
            timeslot_id = timetable.assignments.get(examination.id, "")
            slot = slots.get(timeslot_id, {})
            interval = intervals.get(examination.id, {})
            allocations = timetable.allocations.get(examination.id, ())
            writer.writerow(
                {
                    "algorithm": metadata["algorithm"],
                    "timetable_status": payload["timetable_status"],
                    "policy_name": metadata["policy_name"],
                    "policy_status": metadata["policy_status"],
                    "configuration_json": json.dumps(
                        metadata["configuration"],
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ),
                    "exam_id": examination.id,
                    "exam_name": examination.name,
                    "department_id": examination.department_id,
                    "academic_year": examination.academic_year,
                    "timeslot_id": timeslot_id,
                    "date": slot.get("date", ""),
                    "period_id": slot.get("period_id", ""),
                    "period_start_time": slot.get("period_start_time", ""),
                    "period_end_time": slot.get("period_end_time", ""),
                    "timeslot_start_at": slot.get("start_at", ""),
                    "timeslot_end_at": slot.get("end_at", ""),
                    "exam_start_at": interval.get("start_at", ""),
                    "exam_end_at": interval.get("end_at", ""),
                    "duration_minutes": examination.duration_minutes,
                    "room_ids": ";".join(
                        allocation.room_id for allocation in allocations
                    ),
                    "allocation_count": len(allocations),
                    "student_count": sum(
                        allocation.student_count for allocation in allocations
                    ),
                    "student_ids": ";".join(
                        student_id
                        for allocation in allocations
                        for student_id in allocation.student_ids
                    ),
                    "objective_total": evaluation_payload.get(
                        "objective_total", ""
                    ),
                    "validation_feasible": metadata["validation"].get(
                        "feasible", ""
                    ),
                    "hard_violation_count": metadata["validation"].get(
                        "hard_violation_count", ""
                    ),
                }
            )
    return path


def export_allocations_csv(
    problem: "SchedulingProblem",
    timetable: "Timetable",
    file_path: str | Path,
    *,
    algorithm: str = "",
    configuration: Any = None,
    sharing_policy: "RoomSharingPolicy | None" = None,
    validation_report: Any = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_timetable_export(
        problem,
        timetable,
        algorithm=algorithm,
        configuration=configuration,
        sharing_policy=sharing_policy,
        validation_report=validation_report,
    )
    metadata = payload["metadata"]
    slots = {
        item["timeslot_id"]: item for item in payload["resolved_timeslots"]
    }
    intervals = {
        item["exam_id"]: item
        for item in payload["resolved_exam_intervals"]
    }
    fieldnames = [
        "algorithm",
        "policy_name",
        "policy_status",
        "configuration_json",
        "exam_id",
        "timeslot_id",
        "exam_start_at",
        "exam_end_at",
        "room_id",
        "student_count",
        "student_ids",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for exam_id in sorted(timetable.allocations):
            interval = intervals.get(exam_id, {})
            timeslot_id = timetable.assignments.get(exam_id, "")
            for allocation in sorted(
                timetable.allocations[exam_id],
                key=lambda item: (item.room_id, item.student_ids),
            ):
                writer.writerow(
                    {
                        "algorithm": metadata["algorithm"],
                        "policy_name": metadata["policy_name"],
                        "policy_status": metadata["policy_status"],
                        "configuration_json": json.dumps(
                            metadata["configuration"],
                            ensure_ascii=False,
                            separators=(",", ":"),
                        ),
                        "exam_id": exam_id,
                        "timeslot_id": timeslot_id,
                        "exam_start_at": interval.get("start_at", ""),
                        "exam_end_at": interval.get("end_at", ""),
                        "room_id": allocation.room_id,
                        "student_count": allocation.student_count,
                        "student_ids": ";".join(allocation.student_ids),
                    }
                )
    return path


def _normalize_evaluations(evaluations: Any) -> list[dict[str, Any]]:
    if isinstance(evaluations, Mapping):
        return [_json_ready(evaluations)]
    if isinstance(evaluations, (list, tuple)):
        return [_json_ready(item) for item in evaluations]
    return [_json_ready(evaluations)]


def export_evaluation_json(
    evaluations: Any,
    file_path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "metadata": _json_ready(metadata or {}),
        "evaluations": _normalize_evaluations(evaluations),
    }
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4, ensure_ascii=False)
    return path


def export_evaluation_csv(
    evaluations: Any,
    file_path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = _normalize_evaluations(evaluations)
    metadata_json = json.dumps(
        _json_ready(metadata or {}),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    fieldnames: list[str] = []
    if rows:
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    if "metadata_json" not in fieldnames:
        fieldnames.append("metadata_json")
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            output = dict(row)
            output["metadata_json"] = metadata_json
            for key, value in list(output.items()):
                if isinstance(value, (list, tuple, dict)):
                    output[key] = json.dumps(
                        _json_ready(value),
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )
            writer.writerow(output)
    return path


def export_benchmark_records_json(
    records: Any,
    file_path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        _json_ready(record)
        for record in records
    ]
    payload = {
        "schema_version": "1.0",
        "metadata": _json_ready(metadata or {}),
        "benchmarks": rows,
    }
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4, ensure_ascii=False)
    return path


def export_benchmark_records_csv(
    records: Any,
    file_path: str | Path,
    metadata: Mapping[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [_json_ready(record) for record in records]
    metadata_json = json.dumps(
        _json_ready(metadata or {}),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    if "metadata_json" not in fieldnames:
        fieldnames.append("metadata_json")
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            output = dict(row)
            output["metadata_json"] = metadata_json
            for key, value in list(output.items()):
                if isinstance(value, (list, tuple, dict)):
                    output[key] = json.dumps(
                        _json_ready(value),
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )
            writer.writerow(output)
    return path


build_timetable_export_data = build_timetable_export
export_schedule_json = export_timetable_json
export_schedule_csv = export_timetable_csv
