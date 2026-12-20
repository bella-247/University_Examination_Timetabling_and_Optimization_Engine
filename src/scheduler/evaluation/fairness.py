from dataclasses import dataclass
from statistics import fmean
from typing import Mapping, Sequence

from scheduler.domain.models import DateTimeInterval
from scheduler.domain.timetable import RoomAllocation
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)
class CohortFairnessResult:
    value: float
    round_unit: str
    round_count: int
    cohort_exam_counts: Mapping[tuple[str, int], int]
    cohort_mean_positions: Mapping[tuple[str, int], float]


def _exam_round_positions(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    round_unit: str,
) -> tuple[dict[tuple[str, int], list[float]], int]:
    if round_unit not in {"timeslot", "day"}:
        raise ValueError("fairness_round_unit must be 'timeslot' or 'day'.")
    index = problem.time_index
    if index is None:
        return {}, 0
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    scheduled: list[tuple[str, tuple[str, int], DateTimeInterval, str]] = []
    for exam_id in sorted(assignments):
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        timeslot_id = assignments[exam_id]
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is None:
            continue
        cohort = (examination.department_id, examination.academic_year)
        scheduled.append((exam_id, cohort, interval, timeslot_id))
    if not scheduled:
        return {}, 0
    if round_unit == "day":
        round_keys = sorted({item[2].start_at.date() for item in scheduled})
        round_rank = {key: rank for rank, key in enumerate(round_keys)}
        key_for = lambda item: item[2].start_at.date()
    else:
        round_keys = sorted(
            {item[3] for item in scheduled},
            key=lambda timeslot_id: (
                index.timeslot_intervals[timeslot_id].start_at,
                index.timeslot_intervals[timeslot_id].end_at,
                timeslot_id,
            ),
        )
        round_rank = {key: rank for rank, key in enumerate(round_keys)}
        key_for = lambda item: item[3]
    round_count = len(round_keys)
    positions: dict[tuple[str, int], list[float]] = {}
    for item in scheduled:
        _, cohort, _, _ = item
        rank = round_rank[key_for(item)]
        normalized = 0.0 if round_count <= 1 else rank / (round_count - 1)
        positions.setdefault(cohort, []).append(normalized)
    return positions, round_count


def evaluate_cohort_fairness(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    round_unit: str = "timeslot",
) -> CohortFairnessResult:
    positions, round_count = _exam_round_positions(
        problem,
        assignments,
        round_unit,
    )
    counts = {
        cohort: len(values)
        for cohort, values in positions.items()
    }
    means = {
        cohort: fmean(values)
        for cohort, values in positions.items()
    }
    total_exams = sum(counts.values())
    if total_exams == 0 or round_count <= 1:
        return CohortFairnessResult(
            value=0.0,
            round_unit=round_unit,
            round_count=round_count,
            cohort_exam_counts=counts,
            cohort_mean_positions=means,
        )
    weighted_mean = (
        sum(means[cohort] * counts[cohort] for cohort in counts)
        / total_exams
    )
    value = (
        sum(
            counts[cohort] * (means[cohort] - weighted_mean) ** 2
            for cohort in counts
        )
        / total_exams
    )
    return CohortFairnessResult(
        value=value,
        round_unit=round_unit,
        round_count=round_count,
        cohort_exam_counts=counts,
        cohort_mean_positions=means,
    )


def compute_cohort_fairness(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    round_unit: str = "timeslot",
) -> float:
    return evaluate_cohort_fairness(
        problem,
        assignments,
        round_unit,
    ).value


__all__ = [
    "CohortFairnessResult",
    "compute_cohort_fairness",
    "evaluate_cohort_fairness",
]
