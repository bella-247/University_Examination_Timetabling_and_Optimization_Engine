from collections import defaultdict
from typing import Mapping, Sequence

from scheduler.constraints.cohort_constraints import check_cohort_synchronization
from scheduler.constraints.room_constraints import (
    allocation_views,
    check_room_availability,
    collect_room_views,
    find_room_violations,
    peak_occupancy,
    sharing_violations_from_views,
    usable_capacity_for_room,
)
from scheduler.constraints.student_constraints import (
    check_candidate_student_allocation,
    check_schedule_student_allocations,
)
from scheduler.constraints.temporal_constraints import (
    find_candidate_temporal_violations,
    find_schedule_temporal_violations,
)
from scheduler.domain.models import DateTimeInterval
from scheduler.domain.policies import (
    RoomSharingPolicy,
    UnconfiguredRoomSharingPolicy,
)
from scheduler.domain.timetable import RoomAllocation
from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


class FeasibilityChecker:
    def __init__(
        self,
        problem: SchedulingProblem,
        sharing_policy: RoomSharingPolicy | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.sharing_policy = sharing_policy or UnconfiguredRoomSharingPolicy()
        self.min_break_minutes = min_break_minutes
        self._exams = {exam.id: exam for exam in problem.dataset.examinations}
        self._timeslots = {
            timeslot.id: timeslot for timeslot in problem.dataset.timeslots
        }
        self._rooms = {room.id: room for room in problem.dataset.rooms}

    def examination_interval(
        self,
        exam_id: str,
        timeslot_id: str,
    ) -> DateTimeInterval | None:
        examination = self._exams.get(exam_id)
        if examination is None or self.problem.time_index is None:
            return None
        return self.problem.time_index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )

    def check_slot_basics(
        self,
        exam_id: str,
        timeslot_id: str,
    ) -> tuple[ConstraintViolation, ...]:
        violations: list[ConstraintViolation] = []
        examination = self._exams.get(exam_id)
        if examination is None:
            return (
                ConstraintViolation(
                    code="H13",
                    message=f"Unknown examination '{exam_id}'.",
                    entities=(exam_id,),
                ),
            )
        if timeslot_id not in self._timeslots:
            return (
                ConstraintViolation(
                    code="H13",
                    message=(
                        f"Examination '{exam_id}' references unknown timeslot "
                        f"'{timeslot_id}'."
                    ),
                    entities=(exam_id, timeslot_id),
                ),
            )
        index = self.problem.time_index
        if index is None:
            return (
                ConstraintViolation(
                    code="H13",
                    message="Time index is unavailable.",
                    entities=(exam_id, timeslot_id),
                ),
            )
        period_duration = index.period_duration_minutes(timeslot_id)
        if period_duration is None or examination.duration_minutes > period_duration:
            violations.append(
                ConstraintViolation(
                    code="H9",
                    message=(
                        f"Examination '{exam_id}' duration "
                        f"{examination.duration_minutes} minutes does not fit "
                        f"timeslot '{timeslot_id}'."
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
        return tuple(violations)

    def check_candidate_assignment(
        self,
        exam_id: str,
        timeslot_id: str,
        room_allocations: Sequence[RoomAllocation],
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
    ) -> tuple[ConstraintViolation, ...]:
        violations = list(self.check_slot_basics(exam_id, timeslot_id))
        if any(violation.code == "H13" for violation in violations):
            return tuple(violations)
        examination = self._exams[exam_id]
        violations.extend(
            find_candidate_temporal_violations(
                self.problem,
                exam_id,
                timeslot_id,
                dict(assignments),
                self.min_break_minutes,
            )
        )
        violations.extend(
            check_candidate_student_allocation(
                self.problem,
                exam_id,
                room_allocations,
            )
        )
        interval = self.examination_interval(exam_id, timeslot_id)
        if interval is None:
            return tuple(violations)
        existing_by_room = collect_room_views(
            self.problem,
            assignments,
            allocations,
            exclude_exam_id=exam_id,
        )
        candidate_by_room: dict[str, list] = defaultdict(list)
        for allocation in room_allocations:
            availability_violation = check_room_availability(
                self.problem,
                allocation.room_id,
                timeslot_id,
                examination.duration_minutes,
                exam_id,
            )
            if availability_violation is not None:
                violations.append(availability_violation)
                if allocation.room_id not in self._rooms:
                    continue
            for view in allocation_views(
                self.problem,
                exam_id,
                timeslot_id,
                (allocation,),
            ):
                candidate_by_room[allocation.room_id].append(view)
        for room_id in sorted(candidate_by_room):
            if room_id not in self._rooms:
                continue
            combined = tuple(
                (*existing_by_room.get(room_id, ()), *candidate_by_room[room_id])
            )
            peak, peak_at = peak_occupancy(combined)
            capacity = usable_capacity_for_room(self.problem, room_id)
            if peak > capacity:
                violations.append(
                    ConstraintViolation(
                        code="H6",
                        message=(
                            f"Room '{room_id}' occupancy {peak} exceeds usable "
                            f"capacity {capacity} for candidate examination "
                            f"'{exam_id}'"
                            + (f" at {peak_at.isoformat()}." if peak_at else ".")
                        ),
                        entities=(room_id, exam_id),
                    )
                )
            violations.extend(
                sharing_violations_from_views(
                    room_id,
                    combined,
                    self.sharing_policy,
                )
            )
        return tuple(violations)

    def is_candidate_feasible(
        self,
        exam_id: str,
        timeslot_id: str,
        room_allocations: Sequence[RoomAllocation],
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
    ) -> bool:
        return not self.check_candidate_assignment(
            exam_id,
            timeslot_id,
            room_allocations,
            assignments,
            allocations,
        )

    def check_schedule(
        self,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
    ) -> tuple[ConstraintViolation, ...]:
        violations: list[ConstraintViolation] = []
        exam_ids = set(self._exams)
        assignment_dict = dict(assignments)
        allocation_dict = {
            exam_id: tuple(items)
            for exam_id, items in allocations.items()
        }

        for exam_id in sorted(exam_ids - set(assignment_dict)):
            violations.append(
                ConstraintViolation(
                    code="H1",
                    message=(
                        f"Examination '{exam_id}' is not scheduled exactly once."
                    ),
                    entities=(exam_id,),
                )
            )
        for exam_id in sorted(set(assignment_dict) - exam_ids):
            violations.append(
                ConstraintViolation(
                    code="H13",
                    message=f"Assignment references unknown examination '{exam_id}'.",
                    entities=(exam_id,),
                )
            )
        if exam_ids - set(assignment_dict):
            violations.append(
                ConstraintViolation(
                    code="H12",
                    message="Timetable is only partially assigned.",
                    entities=tuple(sorted(exam_ids - set(assignment_dict))),
                )
            )

        violations.extend(
            check_cohort_synchronization(self.problem, assignment_dict)
        )
        for exam_id in sorted(set(assignment_dict) & exam_ids):
            violations.extend(
                self.check_slot_basics(exam_id, assignment_dict[exam_id])
            )

        violations.extend(
            find_schedule_temporal_violations(
                self.problem,
                assignment_dict,
                self.min_break_minutes,
            )
        )
        violations.extend(
            check_schedule_student_allocations(
                self.problem,
                assignment_dict,
                allocation_dict,
            )
        )
        violations.extend(
            find_room_violations(
                self.problem,
                assignment_dict,
                allocation_dict,
                self.sharing_policy,
            )
        )
        return tuple(violations)

    def is_schedule_feasible(
        self,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
    ) -> bool:
        return not self.check_schedule(assignments, allocations)
