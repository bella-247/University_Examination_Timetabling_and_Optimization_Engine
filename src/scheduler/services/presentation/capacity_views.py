from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Sequence

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import CapacityPolicy
from scheduler.domain.timetable import Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)

class DatasetCapacityPrecheck:
    usable_seat_slots: int
    student_exam_sittings: int
    largest_exam_enrollment: int
    largest_room_usable_capacity: int

    @property
    def seat_slot_headroom(self) -> int:
        return self.usable_seat_slots - self.student_exam_sittings

    @property
    def aggregate_capacity_sufficient(self) -> bool:
        return self.seat_slot_headroom >= 0

    @property
    def requires_room_splitting(self) -> bool:
        return (
            self.largest_exam_enrollment
            > self.largest_room_usable_capacity
        )


@dataclass(frozen=True)
class PeakDemandSummary:
    date: date
    period_id: str
    period_name: str
    student_count: int
    usable_capacity: int
    utilization_ratio: float


@dataclass(frozen=True)
class StudentLoadSummary:
    average_exams_per_active_day: float
    max_exams_per_student_per_day: int
    back_to_back_pairs: int
    students_with_scheduled_exams: int

def build_dataset_capacity_precheck(
    dataset: Dataset,
    capacity_factor: float = 0.5,
) -> DatasetCapacityPrecheck:
    capacity_policy = CapacityPolicy(capacity_factor)
    room_capacities = [
        capacity_policy.usable_capacity(room.physical_capacity)
        for room in dataset.rooms
    ]
    enrollment_counts = {
        examination.id: 0 for examination in dataset.examinations
    }
    for student in dataset.students:
        for exam_id in set(student.exam_ids):
            if exam_id in enrollment_counts:
                enrollment_counts[exam_id] += 1
    sittings = sum(enrollment_counts.values())
    largest_exam = max(enrollment_counts.values(), default=0)
    largest_room = max(room_capacities, default=0)
    return DatasetCapacityPrecheck(
        usable_seat_slots=sum(room_capacities) * len(dataset.timeslots),
        student_exam_sittings=sittings,
        largest_exam_enrollment=largest_exam,
        largest_room_usable_capacity=largest_room,
    )


def build_peak_demand_summary(
    problem: SchedulingProblem,
    timetable: Timetable,
    capacity_factor: float | None = None,
) -> PeakDemandSummary | None:
    index = problem.time_index
    if index is None:
        return None
    factor = (
        problem.room_requirements.capacity_factor
        if capacity_factor is None
        else capacity_factor
    )
    capacity_policy = CapacityPolicy(factor)
    usable_capacity = sum(
        capacity_policy.usable_capacity(room.physical_capacity)
        for room in problem.dataset.rooms
    )
    examinations = {
        examination.id: examination
        for examination in problem.dataset.examinations
    }
    periods = {period.id: period for period in problem.dataset.time_periods}
    timeslots = {slot.id: slot for slot in problem.dataset.timeslots}
    demand: dict[tuple[date, str], int] = {}
    first_start: dict[tuple[date, str], datetime] = {}
    for exam_id, timeslot_id in timetable.assignments.items():
        examination = examinations.get(exam_id)
        timeslot = timeslots.get(timeslot_id)
        if examination is None or timeslot is None:
            continue
        period = periods.get(timeslot.period_id)
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if period is None or interval is None:
            continue
        key = (interval.start_at.date(), period.id)
        demand[key] = demand.get(key, 0) + len(
            problem.enrollment_index.students_for_exam(exam_id)
        )
        first_start[key] = min(
            first_start.get(key, interval.start_at),
            interval.start_at,
        )
    if not demand:
        return None
    peak_key = min(
        demand,
        key=lambda key: (-demand[key], first_start[key], key[1]),
    )
    student_count = demand[peak_key]
    period = periods[peak_key[1]]
    return PeakDemandSummary(
        date=peak_key[0],
        period_id=period.id,
        period_name=period.name,
        student_count=student_count,
        usable_capacity=usable_capacity,
        utilization_ratio=(
            student_count / usable_capacity
            if usable_capacity > 0
            else 0.0
        ),
    )


def build_student_load_summary(
    problem: SchedulingProblem,
    timetable: Timetable,
) -> StudentLoadSummary:
    empty = StudentLoadSummary(
        average_exams_per_active_day=0.0,
        max_exams_per_student_per_day=0,
        back_to_back_pairs=0,
        students_with_scheduled_exams=0,
    )
    index = problem.time_index
    if index is None:
        return empty
    examinations = {
        examination.id: examination
        for examination in problem.dataset.examinations
    }
    intervals = {}
    for exam_id, timeslot_id in timetable.assignments.items():
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is not None:
            intervals[exam_id] = interval
    if not intervals:
        return empty
    total_sittings = 0
    total_active_student_days = 0
    max_daily_exams = 0
    back_to_back_pairs = 0
    students_with_exams = 0
    for pattern, student_count in (
        problem.enrollment_index.enrollment_pattern_counts()
    ):
        scheduled_intervals = [
            intervals[exam_id]
            for exam_id in pattern
            if exam_id in intervals
        ]
        if not scheduled_intervals:
            continue
        students_with_exams += student_count
        total_sittings += student_count * len(scheduled_intervals)
        by_day: dict[date, int] = defaultdict(int)
        for interval in scheduled_intervals:
            by_day[interval.start_at.date()] += 1
        total_active_student_days += student_count * len(by_day)
        for day_count in by_day.values():
            max_daily_exams = max(max_daily_exams, day_count)
            if day_count > 1:
                back_to_back_pairs += student_count * (day_count - 1)
    average = (
        total_sittings / total_active_student_days
        if total_active_student_days > 0
        else 0.0
    )
    return StudentLoadSummary(
        average_exams_per_active_day=average,
        max_exams_per_student_per_day=max_daily_exams,
        back_to_back_pairs=back_to_back_pairs,
        students_with_scheduled_exams=students_with_exams,
    )

