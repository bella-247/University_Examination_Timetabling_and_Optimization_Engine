from dataclasses import dataclass
from typing import Mapping, Sequence

from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.domain.violations import ConstraintViolation
from scheduler.optimization.objective import (
    ObjectiveConfig,
    ObjectiveResult,
    compute_utilization_cost,
    evaluate_objective,
)
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.validation.schedule_validator import (
    ScheduleValidator,
    ValidationReport,
)


@dataclass(frozen=True)
class StudentGapMetrics:
    consecutive_pairs: int = 0
    overlap_pairs: int = 0
    break_violation_count: int = 0
    same_day_gap_count: int = 0
    total_gap_minutes: float = 0.0
    same_day_gap_minutes: float = 0.0
    mean_gap_minutes: float = 0.0
    max_gap_minutes: float = 0.0


@dataclass(frozen=True)
class EvaluationMetrics:
    algorithm: str = ""
    status: SchedulingStatus = SchedulingStatus.SCHEDULED
    feasible: bool = False
    validation_passed: bool = False
    policy_status: str = "NOT_REQUIRED"
    hard_violation_count: int = 0
    hard_violation_codes: tuple[str, ...] = ()
    violations: tuple[ConstraintViolation, ...] = ()
    objective_total: float = 0.0
    fairness: float = 0.0
    utilization: float = 0.0
    fragmentation: float = 0.0
    convenience: float = 0.0
    compactness: float = 0.0
    initial_objective_total: float | None = None
    final_objective_total: float | None = None
    improvement_percentage: float | None = None
    room_utilization_ratio: float = 0.0
    utilization_ratio: float = 0.0
    scheduled_examinations: int = 0
    unscheduled_examinations: int = 0
    unscheduled_exam_ids: tuple[str, ...] = ()
    zero_enrollment_examinations: int = 0
    zero_enrollment_exam_ids: tuple[str, ...] = ()
    rooms_used: int = 0
    timeslots_used: int = 0
    student_gaps: StudentGapMetrics = StudentGapMetrics()
    search_nodes: int = 0
    iterations: int = 0
    allocation_calls: int = 0
    execution_time_seconds: float = 0.0

    @property
    def objective(self) -> ObjectiveResult:
        return ObjectiveResult(
            fairness=self.fairness,
            utilization=self.utilization,
            fragmentation=self.fragmentation,
            convenience=self.convenience,
            compactness=self.compactness,
            total=self.objective_total,
        )

    @property
    def soft_objective(self) -> ObjectiveResult:
        return self.objective

    @property
    def room_utilization(self) -> float:
        return self.room_utilization_ratio

    @property
    def improvement_percent(self) -> float | None:
        return self.improvement_percentage

    def as_dict(self) -> dict[str, object]:
        return {
            "algorithm": self.algorithm,
            "status": self.status.value,
            "feasible": self.feasible,
            "validation_passed": self.validation_passed,
            "policy_status": self.policy_status,
            "hard_violation_count": self.hard_violation_count,
            "hard_violation_codes": list(self.hard_violation_codes),
            "objective_total": self.objective_total,
            "fairness": self.fairness,
            "utilization": self.utilization,
            "fragmentation": self.fragmentation,
            "convenience": self.convenience,
            "compactness": self.compactness,
            "initial_objective_total": self.initial_objective_total,
            "final_objective_total": self.final_objective_total,
            "improvement_percentage": self.improvement_percentage,
            "room_utilization_ratio": self.room_utilization_ratio,
            "scheduled_examinations": self.scheduled_examinations,
            "unscheduled_examinations": self.unscheduled_examinations,
            "unscheduled_exam_ids": list(self.unscheduled_exam_ids),
            "zero_enrollment_examinations": self.zero_enrollment_examinations,
            "zero_enrollment_exam_ids": list(self.zero_enrollment_exam_ids),
            "rooms_used": self.rooms_used,
            "timeslots_used": self.timeslots_used,
            "student_consecutive_pairs": self.student_gaps.consecutive_pairs,
            "student_overlap_pairs": self.student_gaps.overlap_pairs,
            "student_break_violations": self.student_gaps.break_violation_count,
            "student_same_day_gaps": self.student_gaps.same_day_gap_count,
            "student_total_gap_minutes": self.student_gaps.total_gap_minutes,
            "student_same_day_gap_minutes": self.student_gaps.same_day_gap_minutes,
            "student_mean_gap_minutes": self.student_gaps.mean_gap_minutes,
            "student_max_gap_minutes": self.student_gaps.max_gap_minutes,
            "search_nodes": self.search_nodes,
            "iterations": self.iterations,
            "allocation_calls": self.allocation_calls,
            "execution_time_seconds": self.execution_time_seconds,
        }


def calculate_improvement_percentage(
    initial_cost: float,
    final_cost: float,
) -> float | None:
    if initial_cost == 0:
        return None
    return (initial_cost - final_cost) / initial_cost * 100.0


def compute_student_gap_metrics(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    min_break_minutes: int = 120,
) -> StudentGapMetrics:
    index = problem.time_index
    if index is None:
        return StudentGapMetrics()
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    intervals = {}
    for exam_id, timeslot_id in assignments.items():
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is not None:
            intervals[exam_id] = interval
    consecutive_pairs = 0
    overlap_pairs = 0
    break_violation_count = 0
    same_day_gap_count = 0
    gap_minutes_values: list[float] = []
    same_day_gap_minutes = 0.0
    for student in sorted(problem.dataset.students, key=lambda item: item.id):
        scheduled = [
            (intervals[exam_id], exam_id)
            for exam_id in student.exam_ids
            if exam_id in intervals
        ]
        scheduled.sort(
            key=lambda item: (item[0].start_at, item[0].end_at, item[1])
        )
        for position, (first, _) in enumerate(scheduled):
            for second, _ in scheduled[position + 1:]:
                if (
                    first.start_at < second.end_at
                    and second.start_at < first.end_at
                ):
                    overlap_pairs += 1
            if position + 1 >= len(scheduled):
                continue
            consecutive_pairs += 1
            second, _ = scheduled[position + 1]
            if second.start_at < first.end_at and first.start_at < second.end_at:
                continue
            gap = (second.start_at - first.end_at).total_seconds() / 60.0
            if gap < 0:
                gap = 0.0
            gap_minutes_values.append(gap)
            if gap < min_break_minutes:
                break_violation_count += 1
            if first.start_at.date() == second.start_at.date():
                same_day_gap_count += 1
                same_day_gap_minutes += gap
    total_gap = sum(gap_minutes_values)
    mean_gap = total_gap / len(gap_minutes_values) if gap_minutes_values else 0.0
    max_gap = max(gap_minutes_values) if gap_minutes_values else 0.0
    return StudentGapMetrics(
        consecutive_pairs=consecutive_pairs,
        overlap_pairs=overlap_pairs,
        break_violation_count=break_violation_count,
        same_day_gap_count=same_day_gap_count,
        total_gap_minutes=total_gap,
        same_day_gap_minutes=same_day_gap_minutes,
        mean_gap_minutes=mean_gap,
        max_gap_minutes=max_gap,
    )


def evaluate_schedule(
    problem: SchedulingProblem,
    timetable: Timetable,
    algorithm: str = "",
    validation_report: ValidationReport | None = None,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
    execution_time_seconds: float = 0.0,
    search_nodes: int = 0,
    iterations: int = 0,
    allocation_calls: int = 0,
    initial_objective_total: float | None = None,
    final_objective_total: float | None = None,
) -> EvaluationMetrics:
    config = objective_config or ObjectiveConfig()
    report = validation_report or ScheduleValidator(
        problem,
        sharing_policy=sharing_policy,
        min_break_minutes=min_break_minutes,
    ).validate(timetable)
    objective = evaluate_objective(
        problem,
        timetable.assignments,
        timetable.allocations,
        config,
    )
    utilization_cost, utilization_ratio = compute_utilization_cost(
        problem,
        timetable.assignments,
        timetable.allocations,
    )
    exam_ids = {exam.id for exam in problem.dataset.examinations}
    scheduled_ids = set(timetable.assignments) & exam_ids
    unscheduled_ids = tuple(sorted(exam_ids - scheduled_ids))
    zero_enrollment_ids = tuple(
        sorted(
            exam_id
            for exam_id in exam_ids
            if not problem.enrollment_index.students_for_exam(exam_id)
        )
    )
    timeslots_used = len(
        {timetable.assignments[exam_id] for exam_id in scheduled_ids}
    )
    rooms_used = len(
        {
            allocation.room_id
            for exam_id in scheduled_ids
            for allocation in timetable.allocations.get(exam_id, ())
            if allocation.student_ids
        }
    )
    student_gaps = compute_student_gap_metrics(
        problem,
        timetable.assignments,
        min_break_minutes,
    )
    initial_cost = (
        initial_objective_total
        if initial_objective_total is not None
        else objective.total
    )
    final_cost = (
        final_objective_total
        if final_objective_total is not None
        else objective.total
    )
    improvement = calculate_improvement_percentage(initial_cost, final_cost)
    codes = tuple(
        sorted({violation.code for violation in report.violations})
    )
    return EvaluationMetrics(
        algorithm=algorithm,
        status=timetable.status,
        feasible=report.feasible and timetable.status is SchedulingStatus.SCHEDULED,
        validation_passed=report.feasible,
        policy_status=report.policy_status,
        hard_violation_count=len(report.violations),
        hard_violation_codes=codes,
        violations=report.violations,
        objective_total=objective.total,
        fairness=objective.fairness,
        utilization=objective.utilization,
        fragmentation=objective.fragmentation,
        convenience=objective.convenience,
        compactness=objective.compactness,
        initial_objective_total=initial_cost,
        final_objective_total=final_cost,
        improvement_percentage=improvement,
        room_utilization_ratio=utilization_ratio,
        utilization_ratio=utilization_ratio,
        scheduled_examinations=len(scheduled_ids),
        unscheduled_examinations=len(unscheduled_ids),
        unscheduled_exam_ids=unscheduled_ids,
        zero_enrollment_examinations=len(zero_enrollment_ids),
        zero_enrollment_exam_ids=zero_enrollment_ids,
        rooms_used=rooms_used,
        timeslots_used=timeslots_used,
        student_gaps=student_gaps,
        search_nodes=search_nodes,
        iterations=iterations,
        allocation_calls=allocation_calls,
        execution_time_seconds=execution_time_seconds,
    )


compute_evaluation_metrics = evaluate_schedule
evaluate_timetable = evaluate_schedule
