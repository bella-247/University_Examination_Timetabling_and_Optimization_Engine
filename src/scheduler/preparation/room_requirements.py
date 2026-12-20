from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import CapacityPolicy
from scheduler.preparation.enrollment_index import EnrollmentIndex


@dataclass(frozen=True)
class RoomRequirements:
    """Stores examination demand and usable room capacities."""

    exam_student_counts: Mapping[str, int]
    room_usable_capacities: Mapping[str, int]
    capacity_factor: float = 0.5

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "exam_student_counts",
            MappingProxyType(dict(self.exam_student_counts)),
        )
        object.__setattr__(
            self,
            "room_usable_capacities",
            MappingProxyType(dict(self.room_usable_capacities)),
        )

    def students_required(self, exam_id: str) -> int:
        """
        Return the number of students enrolled in an examination.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        return self.exam_student_counts.get(exam_id, 0)

    def usable_capacity(self, room_id: str) -> int:
        """
        Return the usable capacity of a room.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        return self.room_usable_capacities.get(room_id, 0)


def build_room_requirements(
    dataset: Dataset,
    enrollment_index: EnrollmentIndex,
    capacity_factor: float = 0.5,
) -> RoomRequirements:
    """
    Calculate examination student counts and usable room capacities.

    Time Complexity: O(X + R) average
    Space Complexity: O(X + R)

    Where:
        X = number of examinations
        R = number of rooms
    """
    capacity_policy = CapacityPolicy(capacity_factor)

    exam_student_counts = {
        examination.id: len(
            enrollment_index.students_for_exam(examination.id)
        )
        for examination in dataset.examinations
    }

    room_usable_capacities = {
        room.id: capacity_policy.usable_capacity(room.physical_capacity)
        for room in dataset.rooms
    }

    return RoomRequirements(
        exam_student_counts=exam_student_counts,
        room_usable_capacities=room_usable_capacities,
        capacity_factor=capacity_factor,
    )
