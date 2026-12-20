from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import floor
from typing import Mapping, Sequence

from scheduler.domain.models import DateTimeInterval
from scheduler.domain.policies import (
    AllocationInterval,
    RoomSharingPolicy,
    UnconfiguredRoomSharingPolicy,
)
from scheduler.domain.timetable import Timetable
from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)
class ValidationReport:
    violations: tuple[ConstraintViolation, ...] = ()
    checked_examinations: int = 0
    checked_allocations: int = 0
    checked_policy_cases: int = 0

    @property
    def feasible(self) -> bool:
        return not self.violations

    @property
    def valid(self) -> bool:
        return self.feasible

    @property
    def unverified_policy_violations(self) -> tuple[ConstraintViolation, ...]:
        return tuple(
            violation
            for violation in self.violations
            if violation.code == "H7" and violation.unverified
        )

    @property
    def has_unverified_policy(self) -> bool:
        return bool(self.unverified_policy_violations)

    @property
    def policy_status(self) -> str:
        if self.checked_policy_cases == 0:
            return "NOT_REQUIRED"
        if self.has_unverified_policy:
            return "UNVERIFIED"
        if any(violation.code == "H7" for violation in self.violations):
            return "DENIED"
        return "ALLOWED"

    def violations_by_code(self) -> dict[str, tuple[ConstraintViolation, ...]]:
        grouped: dict[str, list[ConstraintViolation]] = defaultdict(list)
        for violation in self.violations:
            grouped[violation.code].append(violation)
        return {
            code: tuple(violations)
            for code, violations in grouped.items()
        }


@dataclass(frozen=True)
class _AllocationRecord:
    exam_id: str
    room_id: str
    student_ids: frozenset[str]
    start_at: datetime
    end_at: datetime


def _overlaps(
    first_start: datetime,
    first_end: datetime,
    second_start: datetime,
    second_end: datetime,
) -> bool:
    return first_start < second_end and second_start < first_end


def _availability_covers(
    room_intervals: Sequence[DateTimeInterval] | None,
    interval: DateTimeInterval,
) -> bool:
    if room_intervals is None:
        return True
    if not room_intervals:
        return False
    try:
        cursor = interval.start_at
        for available in sorted(
            room_intervals,
            key=lambda item: (item.start_at, item.end_at),
        ):
            if available.end_at <= cursor:
                continue
            if available.start_at > cursor:
                return False
            if available.end_at > cursor:
                cursor = available.end_at
            if cursor >= interval.end_at:
                return True
        return cursor >= interval.end_at
    except TypeError:
        return False


class ScheduleValidator:
    def __init__(
        self,
        problem: SchedulingProblem,
        sharing_policy: RoomSharingPolicy | None = None,
        min_break_minutes: int = 120,
        capacity_factor: float | None = None,
    ) -> None:
        self.problem = problem
        self.dataset = problem.dataset
        self.sharing_policy = sharing_policy or UnconfiguredRoomSharingPolicy()
        self.min_break_minutes = min_break_minutes
        self.capacity_factor = (
            capacity_factor
            if capacity_factor is not None
            else problem.room_requirements.capacity_factor
        )
        if self.capacity_factor <= 0 or self.capacity_factor > 1:
            raise ValueError(
                "capacity_factor must be greater than 0 and at most 1."
            )
        self._periods = {period.id: period for period in self.dataset.time_periods}
        self._timeslots = {slot.id: slot for slot in self.dataset.timeslots}
        self._examinations = {
            exam.id: exam for exam in self.dataset.examinations
        }
        self._rooms = {room.id: room for room in self.dataset.rooms}
        self._students = {
            student.id: student for student in self.dataset.students
        }
        self._sections = {
            section.id: section for section in self.dataset.sections
        }
        self._departments = {
            department.id: department for department in self.dataset.departments
        }

    def _timeslot_window(
        self,
        timeslot_id: str,
    ) -> tuple[datetime, datetime, int] | None:
        timeslot = self._timeslots.get(timeslot_id)
        if timeslot is None:
            return None
        period = self._periods.get(timeslot.period_id)
        if period is None:
            return None
        start_at = datetime.combine(timeslot.date, period.start_time)
        end_at = datetime.combine(timeslot.date, period.end_time)
        duration_minutes = int((end_at - start_at).total_seconds() // 60)
        return start_at, end_at, duration_minutes

    def _exam_interval(
        self,
        exam_id: str,
        timeslot_id: str,
    ) -> DateTimeInterval | None:
        examination = self._examinations.get(exam_id)
        if examination is None:
            return None
        window = self._timeslot_window(timeslot_id)
        if window is None:
            return None
        start_at = window[0]
        return DateTimeInterval(
            start_at=start_at,
            end_at=start_at + timedelta(minutes=examination.duration_minutes),
        )

    def _usable_capacity(self, room_id: str) -> int:
        room = self._rooms.get(room_id)
        if room is None:
            return 0
        return floor(room.physical_capacity * self.capacity_factor)

    def _validate_assignments(
        self,
        timetable: Timetable,
        violations: list[ConstraintViolation],
    ) -> dict[str, DateTimeInterval]:
        intervals: dict[str, DateTimeInterval] = {}
        assignments = timetable.assignments
        for exam_id in sorted(self._examinations):
            examination = self._examinations[exam_id]
            cohort_exam_ids = self.problem.cohort_index.examinations_for_cohort(
                examination.department_id,
                examination.academic_year,
            )
            if exam_id not in cohort_exam_ids:
                violations.append(
                    ConstraintViolation(
                        code="H2",
                        message=(
                            f"Examination '{exam_id}' is not represented in "
                            "its derived cohort synchronization index."
                        ),
                        entities=(exam_id,),
                    )
                )
        for exam_id in sorted(self._examinations):
            if exam_id not in assignments:
                violations.append(
                    ConstraintViolation(
                        code="H1",
                        message=(
                            f"Examination '{exam_id}' is not scheduled exactly once."
                        ),
                        entities=(exam_id,),
                    )
                )
        if any(exam_id not in assignments for exam_id in self._examinations):
            violations.append(
                ConstraintViolation(
                    code="H12",
                    message="Timetable has a partial examination assignment.",
                    entities=tuple(
                        sorted(
                            set(self._examinations) - set(assignments)
                        )
                    ),
                )
            )

        for exam_id in sorted(set(assignments) - set(self._examinations)):
            violations.append(
                ConstraintViolation(
                    code="H13",
                    message=(
                        f"Assignment references unknown examination '{exam_id}'."
                    ),
                    entities=(exam_id,),
                )
            )
        for exam_id in sorted(set(self._examinations) & set(assignments)):
            timeslot_id = assignments[exam_id]
            examination = self._examinations[exam_id]
            if not isinstance(timeslot_id, str) or not timeslot_id:
                violations.append(
                    ConstraintViolation(
                        code="H1",
                        message=(
                            f"Examination '{exam_id}' does not have a single "
                            "valid timeslot assignment."
                        ),
                        entities=(exam_id,),
                    )
                )
                continue
            window = self._timeslot_window(timeslot_id)
            if window is None:
                violations.append(
                    ConstraintViolation(
                        code="H13",
                        message=(
                            f"Examination '{exam_id}' references unknown "
                            f"timeslot or period '{timeslot_id}'."
                        ),
                        entities=(exam_id, timeslot_id),
                    )
                )
                continue
            start_at, _, window_minutes = window
            if examination.duration_minutes > window_minutes:
                violations.append(
                    ConstraintViolation(
                        code="H9",
                        message=(
                            f"Examination '{exam_id}' duration "
                            f"{examination.duration_minutes} minutes does not "
                            f"fit timeslot '{timeslot_id}'."
                        ),
                        entities=(exam_id, timeslot_id),
                    )
                )
            if (
                examination.eligible_timeslot_ids is not None
                and timeslot_id not in examination.eligible_timeslot_ids
            ):
                violations.append(
                    ConstraintViolation(
                        code="H10",
                        message=(
                            f"Timeslot '{timeslot_id}' is not eligible for "
                            f"examination '{exam_id}'."
                        ),
                        entities=(exam_id, timeslot_id),
                    )
                )
            intervals[exam_id] = DateTimeInterval(
                start_at=start_at,
                end_at=start_at
                + timedelta(minutes=examination.duration_minutes),
            )
        return intervals

    def _validate_students(
        self,
        timetable: Timetable,
        exam_intervals: Mapping[str, DateTimeInterval],
        violations: list[ConstraintViolation],
    ) -> None:
        for student_id in sorted(self._students):
            student = self._students[student_id]
            scheduled = []
            for exam_id in student.exam_ids:
                interval = exam_intervals.get(exam_id)
                if interval is not None:
                    scheduled.append((interval, exam_id))
            scheduled.sort(
                key=lambda item: (item[0].start_at, item[0].end_at, item[1])
            )
            for index, (first, first_exam_id) in enumerate(scheduled):
                for second, second_exam_id in scheduled[index + 1:]:
                    if _overlaps(
                        first.start_at,
                        first.end_at,
                        second.start_at,
                        second.end_at,
                    ):
                        violations.append(
                            ConstraintViolation(
                                code="H3",
                                message=(
                                    f"Student '{student_id}' has overlapping "
                                    f"examinations '{first_exam_id}' and "
                                    f"'{second_exam_id}'."
                                ),
                                entities=(
                                    student_id,
                                    first_exam_id,
                                    second_exam_id,
                                ),
                            )
                        )
                if index + 1 < len(scheduled):
                    nxt, next_exam_id = scheduled[index + 1]
                    if not _overlaps(
                        first.start_at,
                        first.end_at,
                        nxt.start_at,
                        nxt.end_at,
                    ):
                        gap_minutes = (
                            nxt.start_at - first.end_at
                        ).total_seconds() / 60
                        if gap_minutes < self.min_break_minutes:
                            violations.append(
                                ConstraintViolation(
                                    code="H4",
                                    message=(
                                        f"Student '{student_id}' has only "
                                        f"{gap_minutes:g} minutes between "
                                        f"examinations '{first_exam_id}' and "
                                        f"'{next_exam_id}'; "
                                        f"{self.min_break_minutes} required."
                                    ),
                                    entities=(
                                        student_id,
                                        first_exam_id,
                                        next_exam_id,
                                    ),
                                )
                            )

    def _validate_allocations(
        self,
        timetable: Timetable,
        violations: list[ConstraintViolation],
    ) -> tuple[list[_AllocationRecord], int]:
        records: list[_AllocationRecord] = []
        allocation_count = 0
        exam_ids = set(self._examinations)
        for exam_id in sorted(timetable.allocations):
            if exam_id not in exam_ids:
                violations.append(
                    ConstraintViolation(
                        code="H13",
                        message=(
                            f"Allocations reference unknown examination "
                            f"'{exam_id}'."
                        ),
                        entities=(exam_id,),
                    )
                )
                continue
            if exam_id not in timetable.assignments:
                violations.append(
                    ConstraintViolation(
                        code="H14",
                        message=(
                            f"Room allocations exist for unscheduled "
                            f"examination '{exam_id}'."
                        ),
                        entities=(exam_id,),
                    )
                )
                continue
        for exam_id in sorted(exam_ids):
            enrolled = {
                student.id
                for student in self.dataset.students
                if exam_id in student.exam_ids
            }
            allocations = timetable.allocations.get(exam_id, ())
            seen_students: set[str] = set()
            for allocation in allocations:
                allocation_count += 1
                room = self._rooms.get(allocation.room_id)
                if room is None:
                    violations.append(
                        ConstraintViolation(
                            code="H13",
                            message=(
                                f"Allocation for '{exam_id}' references "
                                f"unknown room '{allocation.room_id}'."
                            ),
                            entities=(exam_id, allocation.room_id),
                        )
                    )
                local_seen: set[str] = set()
                for student_id in allocation.student_ids:
                    if student_id not in self._students:
                        violations.append(
                            ConstraintViolation(
                                code="H13",
                                message=(
                                    f"Allocation for '{exam_id}' references "
                                    f"unknown student '{student_id}'."
                                ),
                                entities=(
                                    exam_id,
                                    allocation.room_id,
                                    student_id,
                                ),
                            )
                        )
                        continue
                    if student_id in local_seen or student_id in seen_students:
                        violations.append(
                            ConstraintViolation(
                                code="H11",
                                message=(
                                    f"Student '{student_id}' is allocated to "
                                    f"multiple rooms or repeated for "
                                    f"examination '{exam_id}'."
                                ),
                                entities=(
                                    student_id,
                                    exam_id,
                                    allocation.room_id,
                                ),
                            )
                        )
                    local_seen.add(student_id)
                    seen_students.add(student_id)
                    if student_id not in enrolled:
                        violations.append(
                            ConstraintViolation(
                                code="H14",
                                message=(
                                    f"Student '{student_id}' is not enrolled "
                                    f"in examination '{exam_id}'."
                                ),
                                entities=(
                                    student_id,
                                    exam_id,
                                    allocation.room_id,
                                ),
                            )
                        )
                if exam_id in timetable.assignments and room is not None:
                    interval = self._exam_interval(
                        exam_id,
                        timetable.assignments[exam_id],
                    )
                    if interval is None:
                        continue
                    if not _availability_covers(
                        room.available_intervals,
                        interval,
                    ):
                        violations.append(
                            ConstraintViolation(
                                code="H8",
                                message=(
                                    f"Room '{allocation.room_id}' is not "
                                    f"available for the complete examination "
                                    f"interval of '{exam_id}' in timeslot "
                                    f"'{timetable.assignments[exam_id]}'."
                                ),
                                entities=(
                                    exam_id,
                                    allocation.room_id,
                                    timetable.assignments[exam_id],
                                ),
                            )
                        )
                    records.append(
                        _AllocationRecord(
                            exam_id=exam_id,
                            room_id=allocation.room_id,
                            student_ids=frozenset(allocation.student_ids),
                            start_at=interval.start_at,
                            end_at=interval.end_at,
                        )
                    )
            if exam_id in timetable.assignments:
                for student_id in sorted(enrolled - seen_students):
                    violations.append(
                        ConstraintViolation(
                            code="H5",
                            message=(
                                f"Enrolled student '{student_id}' is not "
                                f"allocated to a room for examination "
                                f"'{exam_id}'."
                            ),
                            entities=(student_id, exam_id),
                        )
                    )
        return records, allocation_count

    def _validate_rooms(
        self,
        records: Sequence[_AllocationRecord],
        violations: list[ConstraintViolation],
    ) -> int:
        grouped: dict[str, list[_AllocationRecord]] = defaultdict(list)
        for record in records:
            grouped[record.room_id].append(record)
        policy_cases = 0
        for room_id in sorted(grouped):
            room_records = grouped[room_id]
            events: dict[datetime, int] = defaultdict(int)
            for record in room_records:
                count = len(record.student_ids)
                if count <= 0:
                    continue
                events[record.start_at] += count
                events[record.end_at] -= count
            current = 0
            peak = 0
            peak_at: datetime | None = None
            for timestamp in sorted(events):
                current += events[timestamp]
                if current > peak:
                    peak = current
                    peak_at = timestamp
            usable = self._usable_capacity(room_id)
            if peak > usable:
                violations.append(
                    ConstraintViolation(
                        code="H6",
                        message=(
                            f"Room '{room_id}' reconstructed occupancy {peak} "
                            f"exceeds usable capacity {usable}"
                            + (
                                f" at {peak_at.isoformat()}."
                                if peak_at is not None
                                else "."
                            )
                        ),
                        entities=(room_id,),
                    )
                )

            participating: set[int] = set()
            for index, first in enumerate(room_records):
                for second_index in range(index + 1, len(room_records)):
                    second = room_records[second_index]
                    if first.exam_id == second.exam_id:
                        continue
                    if _overlaps(
                        first.start_at,
                        first.end_at,
                        second.start_at,
                        second.end_at,
                    ):
                        participating.add(index)
                        participating.add(second_index)
            if not participating:
                continue
            policy_cases += 1
            views = tuple(
                AllocationInterval(
                    exam_id=room_records[index].exam_id,
                    room_id=room_id,
                    student_ids=room_records[index].student_ids,
                    start_at=room_records[index].start_at,
                    end_at=room_records[index].end_at,
                )
                for index in sorted(
                    participating,
                    key=lambda item: (
                        room_records[item].exam_id,
                        room_records[item].start_at,
                        room_records[item].end_at,
                    ),
                )
            )
            result = self.sharing_policy.evaluate(room_id, views)
            if not result.allowed:
                violations.append(
                    ConstraintViolation(
                        code="H7",
                        message=(
                            f"Room-sharing policy '{result.policy_name}' "
                            f"returned {result.decision.value} for room "
                            f"'{room_id}': {result.reason}"
                        ),
                        entities=(
                            room_id,
                            *sorted({record.exam_id for record in room_records}),
                        ),
                        unverified=result.unverifiable,
                        policy_name=result.policy_name,
                    )
                )
        return policy_cases

    def validate(self, timetable: Timetable) -> ValidationReport:
        violations: list[ConstraintViolation] = []
        exam_intervals = self._validate_assignments(timetable, violations)
        self._validate_students(timetable, exam_intervals, violations)
        records, allocation_count = self._validate_allocations(
            timetable,
            violations,
        )
        policy_cases = self._validate_rooms(records, violations)
        return ValidationReport(
            violations=tuple(violations),
            checked_examinations=len(self._examinations),
            checked_allocations=allocation_count,
            checked_policy_cases=policy_cases,
        )


def validate_timetable(
    problem: SchedulingProblem,
    timetable: Timetable,
    sharing_policy: RoomSharingPolicy | None = None,
    min_break_minutes: int = 120,
    capacity_factor: float | None = None,
) -> ValidationReport:
    return ScheduleValidator(
        problem,
        sharing_policy=sharing_policy,
        min_break_minutes=min_break_minutes,
        capacity_factor=capacity_factor,
    ).validate(timetable)
