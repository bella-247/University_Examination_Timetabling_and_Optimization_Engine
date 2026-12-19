from dataclasses import dataclass
from math import floor

from scheduler.domain.dataset import Dataset
from scheduler.preparation.enrollment_index import EnrollmentIndex


@dataclass(frozen=True)
class RoomRequirements:
    """Stores examination demand and usable room capacities."""

    exam_student_counts: dict[str, int]
    room_usable_capacities: dict[str, int]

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
    if not 0 < capacity_factor <= 1:
        raise ValueError("capacity_factor must be greater than 0 and at most 1.")

    exam_student_counts = {
        examination.id: len(
            enrollment_index.students_for_exam(examination.id)
        )
        for examination in dataset.examinations
    }

    room_usable_capacities = {
        room.id: floor(room.physical_capacity * capacity_factor)
        for room in dataset.rooms
    }

    return RoomRequirements(
        exam_student_counts=exam_student_counts,
        room_usable_capacities=room_usable_capacities,
    )