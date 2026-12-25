from dataclasses import dataclass, field
from typing import Mapping, Sequence

from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass
class ScheduleState:
    problem: SchedulingProblem
    sharing_policy: RoomSharingPolicy | None = None
    assignments: dict[str, str] = field(default_factory=dict)
    allocations: dict[str, tuple[RoomAllocation, ...]] = field(default_factory=dict)

    def apply_assignment(
        self,
        exam_id: str,
        timeslot_id: str,
        allocations: Sequence[RoomAllocation],
    ) -> None:
        if exam_id in self.assignments:
            raise ValueError(
                f"Examination '{exam_id}' is already assigned in this state."
            )
        self.assignments[exam_id] = timeslot_id
        self.allocations[exam_id] = tuple(allocations)

    def undo_assignment(self, exam_id: str) -> None:
        self.assignments.pop(exam_id, None)
        self.allocations.pop(exam_id, None)

    def snapshot(
        self,
    ) -> tuple[dict[str, str], dict[str, tuple[RoomAllocation, ...]]]:
        return dict(self.assignments), dict(self.allocations)

    def restore(
        self,
        snapshot: tuple[
            Mapping[str, str],
            Mapping[str, Sequence[RoomAllocation]],
        ],
    ) -> None:
        assignments, allocations = snapshot
        self.assignments = dict(assignments)
        self.allocations = {
            exam_id: tuple(items)
            for exam_id, items in allocations.items()
        }

    def copy(self) -> "ScheduleState":
        return ScheduleState(
            problem=self.problem,
            sharing_policy=self.sharing_policy,
            assignments=dict(self.assignments),
            allocations=dict(self.allocations),
        )

    def is_complete(self) -> bool:
        return all(
            exam.id in self.assignments
            for exam in self.problem.dataset.examinations
        )

    def to_timetable(
        self,
        status: SchedulingStatus = SchedulingStatus.SCHEDULED,
    ) -> Timetable:
        return Timetable(
            status=status,
            assignments=dict(self.assignments),
            allocations={
                exam_id: tuple(items)
                for exam_id, items in self.allocations.items()
            },
        )

    @classmethod
    def from_timetable(
        cls,
        problem: SchedulingProblem,
        timetable: Timetable,
        sharing_policy: RoomSharingPolicy | None = None,
    ) -> "ScheduleState":
        return cls(
            problem=problem,
            sharing_policy=sharing_policy,
            assignments=dict(timetable.assignments),
            allocations={
                exam_id: tuple(items)
                for exam_id, items in timetable.allocations.items()
            },
        )
