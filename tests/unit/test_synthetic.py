import pytest

from scheduler.data.synthetic import generate_synthetic_dataset
from scheduler.data.validator import validate_dataset


def test_generate_synthetic_dataset():
    dataset = generate_synthetic_dataset()

    assert len(dataset.departments) == 3
    assert len(dataset.sections) == 6
    assert len(dataset.students) == 300
    assert len(dataset.examinations) == 15
    assert len(dataset.rooms) == 5
    assert len(dataset.time_periods) == 2
    assert len(dataset.timeslots) == 10


def test_generate_synthetic_dataset_is_valid():
    dataset = generate_synthetic_dataset()

    assert validate_dataset(dataset) == dataset


def test_generator_is_reproducible():
    first = generate_synthetic_dataset(seed=21)
    second = generate_synthetic_dataset(seed=21)

    assert first == second


def test_different_seeds_produce_different_enrollments():
    first = generate_synthetic_dataset(seed=21)
    second = generate_synthetic_dataset(seed=99)

    first_enrollments = [
        student.exam_ids for student in first.students
    ]
    second_enrollments = [
        student.exam_ids for student in second.students
    ]

    assert first_enrollments != second_enrollments


@pytest.mark.parametrize(
    "parameter",
    [
        "department_count",
        "sections_per_department",
        "students_per_section",
        "examinations_per_department",
        "room_count",
        "scheduling_days",
    ],
)
def test_generator_rejects_non_positive_parameters(parameter):
    with pytest.raises(ValueError, match="must be greater than zero"):
        generate_synthetic_dataset(**{parameter: 0})


def test_generator_rejects_negative_parameters():
    with pytest.raises(ValueError, match="must be greater than zero"):
        generate_synthetic_dataset(students_per_section=-5)