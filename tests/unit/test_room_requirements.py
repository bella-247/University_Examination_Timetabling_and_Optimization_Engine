import pytest

from scheduler.data.synthetic import generate_synthetic_dataset
from scheduler.preparation.enrollment_index import build_enrollment_index
from scheduler.preparation.room_requirements import (
    RoomRequirements,
    build_room_requirements,
)


@pytest.fixture
def dataset():
    return generate_synthetic_dataset()


@pytest.fixture
def enrollment_index(dataset):
    return build_enrollment_index(dataset)


@pytest.fixture
def requirements(dataset, enrollment_index):
    return build_room_requirements(dataset, enrollment_index)


def test_build_room_requirements(requirements):
    assert isinstance(requirements, RoomRequirements)

    assert len(requirements.exam_student_counts) == 15
    assert len(requirements.room_usable_capacities) == 5


def test_calculate_exam_student_counts(requirements):
    assert requirements.students_required("D001-EX001") == 100
    assert requirements.students_required("D002-EX001") == 100


def test_calculate_usable_room_capacities(requirements):
    assert requirements.usable_capacity("R001") == 30
    assert requirements.usable_capacity("R005") == 30


def test_custom_capacity_factor(dataset, enrollment_index):
    requirements = build_room_requirements(
        dataset,
        enrollment_index,
        capacity_factor=0.75,
    )

    assert requirements.usable_capacity("R001") == 45


def test_capacity_factor_rounds_down(dataset, enrollment_index):
    requirements = build_room_requirements(
        dataset,
        enrollment_index,
        capacity_factor=0.33,
    )

    assert requirements.usable_capacity("R001") == 19


@pytest.mark.parametrize(
    "capacity_factor",
    [0, -0.5, 1.1, 2],
)
def test_reject_invalid_capacity_factor(
    dataset,
    enrollment_index,
    capacity_factor,
):
    with pytest.raises(ValueError, match="capacity_factor"):
        build_room_requirements(
            dataset,
            enrollment_index,
            capacity_factor=capacity_factor,
        )


def test_unknown_exam_returns_zero(requirements):
    assert requirements.students_required("UNKNOWN") == 0


def test_unknown_room_returns_zero(requirements):
    assert requirements.usable_capacity("UNKNOWN") == 0


def test_empty_dataset():
    from scheduler.domain.dataset import Dataset

    dataset = Dataset()
    enrollment_index = build_enrollment_index(dataset)

    requirements = build_room_requirements(
        dataset,
        enrollment_index,
    )

    assert requirements.exam_student_counts == {}
    assert requirements.room_usable_capacities == {}


def test_examination_without_enrolled_students(dataset, enrollment_index):
    from scheduler.domain.models import Examination

    dataset.examinations.append(
        Examination(
            id="EX-EMPTY",
            name="Empty Examination",
            department_id="D001",
            academic_year=3,
            duration_minutes=120,
        )
    )

    requirements = build_room_requirements(
        dataset,
        enrollment_index,
    )

    assert requirements.students_required("EX-EMPTY") == 0