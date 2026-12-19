import pytest

from scheduler.data.synthetic import generate_synthetic_dataset
from scheduler.domain.models import Student
from scheduler.preparation.problem_builder import (
    SchedulingProblem,
    build_scheduling_problem,
)


@pytest.fixture
def dataset():
    return generate_synthetic_dataset()


@pytest.fixture
def problem(dataset):
    return build_scheduling_problem(dataset)


def test_build_scheduling_problem_returns_expected_type(problem):
    assert isinstance(problem, SchedulingProblem)


def test_problem_contains_original_dataset(dataset, problem):
    assert problem.dataset == dataset


def test_problem_contains_enrollment_index(problem):
    assert problem.enrollment_index.exams_for_student(
        "D001-S001-ST0001"
    ) == frozenset({
        "D001-EX001",
        "D001-EX002",
        "D001-EX003",
        "D001-EX004",
        "D001-EX005",
    })


def test_problem_contains_cohort_index(problem):
    assert problem.cohort_index.sections_for_cohort(
        "D001",
        3,
    ) == frozenset({
        "D001-S001",
        "D001-S002",
    })


def test_problem_contains_room_requirements(problem):
    assert problem.room_requirements.students_required(
        "D001-EX001"
    ) == 100

    assert problem.room_requirements.usable_capacity("R001") == 30


def test_custom_capacity_factor(dataset):
    problem = build_scheduling_problem(
        dataset,
        capacity_factor=0.75,
    )

    assert problem.room_requirements.usable_capacity("R001") == 45


def test_builder_rejects_invalid_dataset(dataset):
    dataset.students.append(
        Student(
            id="ST-INVALID",
            name="Invalid Student",
            section_id="UNKNOWN-SECTION",
            exam_ids=["D001-EX001"],
        )
    )

    with pytest.raises(ValueError, match="Dataset validation failed"):
        build_scheduling_problem(dataset)


def test_builder_rejects_invalid_capacity_factor(dataset):
    with pytest.raises(ValueError, match="capacity_factor"):
        build_scheduling_problem(
            dataset,
            capacity_factor=0,
        )


def test_builder_handles_empty_dataset():
    from scheduler.domain.dataset import Dataset

    problem = build_scheduling_problem(Dataset())

    assert problem.dataset == Dataset()
    assert problem.enrollment_index.student_to_exams == {}
    assert problem.cohort_index.cohort_to_sections == {}
    assert problem.room_requirements.exam_student_counts == {}