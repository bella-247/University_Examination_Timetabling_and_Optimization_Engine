from dataclasses import dataclass

from scheduler.data.validator import (
    SemanticIssue,
    SemanticValidationError,
    collect_semantic_issues,
    validate_dataset,
    validate_enrollment_policy,
)
from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import EnrollmentPolicy
from scheduler.graph.conflict_graph import ConflictGraph, build_conflict_graph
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
from scheduler.preparation.time_index import TimeIndex, build_time_index


@dataclass(frozen=True)
class SchedulingProblem:
    """Contains validated data and all derived scheduling structures."""

    dataset: Dataset
    enrollment_index: EnrollmentIndex
    cohort_index: CohortIndex
    room_requirements: RoomRequirements
    time_index: TimeIndex | None = None
    conflict_graph: ConflictGraph | None = None
    semantic_issues: tuple[SemanticIssue, ...] = ()

    def __post_init__(self) -> None:
        if self.time_index is None:
            object.__setattr__(
                self,
                "time_index",
                build_time_index(self.dataset),
            )
        if self.conflict_graph is None:
            object.__setattr__(
                self,
                "conflict_graph",
                build_conflict_graph(self.dataset, self.enrollment_index),
            )


def build_scheduling_problem(
    dataset: Dataset,
    capacity_factor: float = 0.5,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> SchedulingProblem:
    """
    Validate a dataset and build its scheduling problem representation.

    Time Complexity: O(N + E + sum(k_s^2)) average
    Space Complexity: O(N + E + V + K)

    Where:
        N = total number of dataset entities
        E = total number of student-examination enrollments
        k_s = number of examinations taken by student s
        V = number of conflict-graph vertices
        K = number of distinct cohorts
    """
    validated_dataset = validate_dataset(dataset)
    policy = enrollment_policy or EnrollmentPolicy()
    enrollment_issues = validate_enrollment_policy(
        validated_dataset,
        policy,
    )
    if enrollment_issues:
        raise SemanticValidationError(enrollment_issues)

    enrollment_index = build_enrollment_index(validated_dataset)
    cohort_index = build_cohort_index(validated_dataset)
    room_requirements = build_room_requirements(
        validated_dataset,
        enrollment_index,
        capacity_factor,
    )
    time_index = build_time_index(validated_dataset)
    conflict_graph = build_conflict_graph(
        validated_dataset,
        enrollment_index,
    )
    semantic_issues = collect_semantic_issues(
        validated_dataset,
        capacity_factor=capacity_factor,
        enrollment_policy=policy,
    )

    return SchedulingProblem(
        dataset=validated_dataset,
        enrollment_index=enrollment_index,
        cohort_index=cohort_index,
        room_requirements=room_requirements,
        time_index=time_index,
        conflict_graph=conflict_graph,
        semantic_issues=semantic_issues,
    )
