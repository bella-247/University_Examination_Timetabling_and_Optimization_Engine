from dataclasses import dataclass

from scheduler.data.validator import validate_dataset
from scheduler.domain.dataset import Dataset
from scheduler.preparation.cohort_index import (
    CohortIndex,
    build_cohort_index,
)
from scheduler.preparation.enrollment_index import (
    EnrollmentIndex,
    build_enrollment_index,
)
from scheduler.preparation.room_requirements import (
    RoomRequirements,
    build_room_requirements,
)


@dataclass(frozen=True)
class SchedulingProblem:
    """Contains validated data and all derived scheduling structures."""

    dataset: Dataset
    enrollment_index: EnrollmentIndex
    cohort_index: CohortIndex
    room_requirements: RoomRequirements


def build_scheduling_problem(
    dataset: Dataset,
    capacity_factor: float = 0.5,
) -> SchedulingProblem:
    """
    Validate a dataset and build its scheduling problem representation.

    Time Complexity: O(N + E) average
    Space Complexity: O(N + E)

    Where:
        N = total number of dataset entities
        E = total student-examination enrollments
    """
    validated_dataset = validate_dataset(dataset)

    enrollment_index = build_enrollment_index(validated_dataset)
    cohort_index = build_cohort_index(validated_dataset)
    room_requirements = build_room_requirements(
        validated_dataset,
        enrollment_index,
        capacity_factor,
    )

    return SchedulingProblem(
        dataset=validated_dataset,
        enrollment_index=enrollment_index,
        cohort_index=cohort_index,
        room_requirements=room_requirements,
    )