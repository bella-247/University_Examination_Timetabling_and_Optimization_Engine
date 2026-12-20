from dataclasses import dataclass, field
from math import ceil, isfinite
from typing import Mapping, Sequence

from scheduler.constraints.room_constraints import (
    availability_covers,
    collect_room_views,
    usable_capacity_for_room,
)
from scheduler.domain.timetable import RoomAllocation
from scheduler.evaluation.fairness import evaluate_cohort_fairness
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)
class ObjectiveWeights:
    fairness: float = 1.0
    utilization: float = 1.0
    fragmentation: float = 1.0
    convenience: float = 1.0
    compactness: float = 1.0

    def __post_init__(self) -> None:
        for name, value in (
            ("fairness", self.fairness),
            ("utilization", self.utilization),
            ("fragmentation", self.fragmentation),
            ("convenience", self.convenience),
            ("compactness", self.compactness),
        ):
            if not isfinite(value) or value < 0:
                raise ValueError(f"Objective weight '{name}' must be finite and non-negative.")


@dataclass(frozen=True)
class ObjectiveConfig:
    weights: ObjectiveWeights = field(default_factory=ObjectiveWeights)
    fairness_round_unit: str = "timeslot"
    max_exams_per_student_per_day: int = 2
    same_day_gap_threshold_minutes: int = 180
    convenience_load_weight: float = 1.0
    convenience_gap_weight: float = 1.0
    compactness_day_weight: float = 1.0
    compactness_span_weight: float = 1.0

    def __post_init__(self) -> None:
        if self.fairness_round_unit not in {"timeslot", "day"}:
            raise ValueError("fairness_round_unit must be 'timeslot' or 'day'.")
        if self.max_exams_per_student_per_day < 1:
            raise ValueError("max_exams_per_student_per_day must be at least 1.")
        if self.same_day_gap_threshold_minutes < 0:
            raise ValueError("same_day_gap_threshold_minutes must be non-negative.")
        for name, value in (
            ("convenience_load_weight", self.convenience_load_weight),
            ("convenience_gap_weight", self.convenience_gap_weight),
            ("compactness_day_weight", self.compactness_day_weight),
            ("compactness_span_weight", self.compactness_span_weight),
        ):
            if not isfinite(value) or value < 0:
                raise ValueError(f"Objective setting '{name}' must be finite and non-negative.")


@dataclass(frozen=True)
class ObjectiveResult:
    fairness: float
    utilization: float
    fragmentation: float
    convenience: float
    compactness: float
    total: float

    @property
    def Cf(self) -> float:
        return self.fairness

    @property
    def Cu(self) -> float:
        return self.utilization

    @property
    def Cr(self) -> float:
        return self.fragmentation

    @property
    def Cs(self) -> float:
        return self.convenience

    @property
    def Cc(self) -> float:
        return self.compactness

    def as_dict(self) -> dict[str, float]:
        return {
            "fairness": self.fairness,
            "utilization": self.utilization,
            "fragmentation": self.fragmentation,
            "convenience": self.convenience,
            "compactness": self.compactness,
            "total": self.total,
        }


def compute_utilization_cost(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]],
) -> tuple[float, float]:
    views_by_room = collect_room_views(problem, assignments, allocations)
    total_student_minutes = 0.0
    total_capacity_minutes = 0.0
    for room_id, views in views_by_room.items():
        capacity = usable_capacity_for_room(problem, room_id)
        if capacity <= 0:
            continue
        boundaries = sorted(
            {view.start_at for view in views}
            | {view.end_at for view in views}
        )
        for start_at, end_at in zip(boundaries, boundaries[1:]):
            if end_at <= start_at:
                continue
            active = [
                view for view in views
                if view.start_at < end_at and view.end_at > start_at
            ]
            if not active:
                continue
            occupancy = sum(view.student_count for view in active)
            duration_minutes = (end_at - start_at).total_seconds() / 60
            total_student_minutes += occupancy * duration_minutes
            total_capacity_minutes += capacity * duration_minutes
    utilization_ratio = (
        total_student_minutes / total_capacity_minutes
        if total_capacity_minutes > 0
        else 0.0
    )
    utilization_ratio = max(0.0, min(1.0, utilization_ratio))
    return 1.0 - utilization_ratio, utilization_ratio


def compute_fragmentation_cost(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]],
) -> float:
    index = problem.time_index
    if index is None:
        return 0.0
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    rooms = list(problem.dataset.rooms)
    penalty = 0.0
    for exam_id in sorted(assignments):
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        enrollment = problem.room_requirements.students_required(exam_id)
        if enrollment <= 0:
            continue
        used_rooms = len({
            allocation.room_id
            for allocation in allocations.get(exam_id, ())
            if allocation.student_ids
        })
        if used_rooms <= 1:
            continue
        interval = index.examination_interval(
            assignments[exam_id],
            examination.duration_minutes,
        )
        if interval is None:
            continue
        usable_room_capacities = [
            usable_capacity_for_room(problem, room.id)
            for room in rooms
            if availability_covers(room, interval)
            and usable_capacity_for_room(problem, room.id) > 0
        ]
        if not usable_room_capacities:
            continue
        minimum_rooms = ceil(enrollment / max(usable_room_capacities))
        penalty += max(0, used_rooms - minimum_rooms)
    return float(penalty)


def compute_convenience_cost(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    config: ObjectiveConfig,
) -> float:
    index = problem.time_index
    if index is None:
        return 0.0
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
    load_excess = 0
    gap_excess_minutes = 0.0
    for exam_pattern, student_count in (
        problem.enrollment_index.enrollment_pattern_counts()
    ):
        by_day: dict = {}
        for exam_id in exam_pattern:
            interval = intervals.get(exam_id)
            if interval is None:
                continue
            by_day.setdefault(interval.start_at.date(), []).append(interval)
        for day_intervals in by_day.values():
            if len(day_intervals) > 1:
                day_intervals.sort(
                    key=lambda item: (item.start_at, item.end_at)
                )
            if len(day_intervals) > config.max_exams_per_student_per_day:
                load_excess += (
                    len(day_intervals)
                    - config.max_exams_per_student_per_day
                ) * student_count
            for first, second in zip(day_intervals, day_intervals[1:]):
                gap_minutes = (
                    second.start_at - first.end_at
                ).total_seconds() / 60
                if gap_minutes > config.same_day_gap_threshold_minutes:
                    gap_excess_minutes += (
                        gap_minutes - config.same_day_gap_threshold_minutes
                    ) * student_count
    return (
        load_excess * config.convenience_load_weight
        + (gap_excess_minutes / 60.0) * config.convenience_gap_weight
    )


def compute_compactness_cost(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    config: ObjectiveConfig,
) -> float:
    index = problem.time_index
    if index is None or not assignments:
        return 0.0
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    dates = []
    used_timeslots: set[str] = set()
    for exam_id, timeslot_id in assignments.items():
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is None:
            continue
        used_timeslots.add(timeslot_id)
        dates.append(interval.start_at.date())
    if not dates:
        return 0.0
    used_days = len(set(dates))
    span_days = (max(dates) - min(dates)).days + 1
    used_timeslots_excess = max(0, len(used_timeslots) - 1)
    used_days_excess = max(0, used_days - 1)
    span_gap_days = max(0, span_days - used_days)
    return (
        float(used_timeslots_excess)
        + config.compactness_day_weight * used_days_excess
        + config.compactness_span_weight * span_gap_days
    )


def evaluate_objective(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]] | None = None,
    config: ObjectiveConfig | None = None,
) -> ObjectiveResult:
    config = config or ObjectiveConfig()
    allocations = allocations or {}
    fairness = evaluate_cohort_fairness(
        problem,
        assignments,
        config.fairness_round_unit,
    ).value
    utilization, _ = compute_utilization_cost(
        problem,
        assignments,
        allocations,
    )
    fragmentation = compute_fragmentation_cost(
        problem,
        assignments,
        allocations,
    )
    convenience = compute_convenience_cost(
        problem,
        assignments,
        config,
    )
    compactness = compute_compactness_cost(
        problem,
        assignments,
        config,
    )
    weights = config.weights
    total = (
        weights.fairness * fairness
        + weights.utilization * utilization
        + weights.fragmentation * fragmentation
        + weights.convenience * convenience
        + weights.compactness * compactness
    )
    return ObjectiveResult(
        fairness=fairness,
        utilization=utilization,
        fragmentation=fragmentation,
        convenience=convenience,
        compactness=compactness,
        total=total,
    )


ObjectiveComponents = ObjectiveResult
