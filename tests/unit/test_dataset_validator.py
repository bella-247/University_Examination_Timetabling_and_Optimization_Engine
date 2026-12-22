from datetime import datetime, timezone

import pytest

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    Department,
    Section,
    Student,
    Examination,
    Room,
    TimePeriod,
    Timeslot,
    DateTimeInterval,
)
from scheduler.data.validator import validate_dataset


# Test Fixtures

def create_valid_dataset() -> Dataset:
    """Create a minimal valid dataset for testing."""

    department = Department(
        id="DEP001",
        name="Software Engineering",
    )

    section = Section(
        id="SEC001",
        name="SE-3A",
        department_id="DEP001",
        academic_year=3,
    )

    student = Student(
        id="STU001",
        name="Abel",
        section_id="SEC001",
        exam_ids=["EXM001"],
    )

    examination = Examination(
        id="EXM001",
        name="Data Structures",
        department_id="DEP001",
        academic_year=3,
        duration_minutes=120,
        eligible_timeslot_ids=["TS001"],
    )

    room = Room(
        id="ROM001",
        name="Room 101",
        physical_capacity=100,
    )

    period = TimePeriod(
        id="PER001",
        name="Morning",
        start_time="09:00",
        end_time="12:00",
    )

    timeslot = Timeslot(
        id="TS001",
        date="2027-01-10",
        period_id="PER001",
    )

    return Dataset(
        departments=[department],
        sections=[section],
        students=[student],
        examinations=[examination],
        rooms=[room],
        time_periods=[period],
        timeslots=[timeslot],
    )


# Valid Dataset Tests

def test_valid_dataset_passes_validation():
    """A dataset with valid references should pass."""

    dataset = create_valid_dataset()

    result = validate_dataset(dataset)

    assert result is dataset


def test_empty_dataset_passes_validation():
    """An empty dataset should pass structural validation."""

    dataset = Dataset()

    assert validate_dataset(dataset) is dataset


# Duplicate ID Tests

@pytest.mark.parametrize(
    ("entity_collection", "duplicate_entity", "entity_name"),
    [
        (
            "departments",
            Department(id="DEP001", name="Duplicate"),
            "department",
        ),
        (
            "sections",
            Section(
                id="SEC001",
                name="Duplicate",
                department_id="DEP001",
                academic_year=3,
            ),
            "section",
        ),
        (
            "students",
            Student(
                id="STU001",
                name="Duplicate",
                section_id="SEC001",
            ),
            "student",
        ),
        (
            "examinations",
            Examination(
                id="EXM001",
                name="Duplicate",
                department_id="DEP001",
                academic_year=3,
                duration_minutes=120,
            ),
            "examination",
        ),
        (
            "rooms",
            Room(
                id="ROM001",
                name="Duplicate",
                physical_capacity=50,
            ),
            "room",
        ),
        (
            "time_periods",
            TimePeriod(
                id="PER001",
                name="Duplicate",
                start_time="13:00",
                end_time="15:00",
            ),
            "time period",
        ),
        (
            "timeslots",
            Timeslot(
                id="TS001",
                date="2027-01-11",
                period_id="PER001",
            ),
            "timeslot",
        ),
    ],
)
def test_duplicate_entity_ids_are_rejected(
    entity_collection,
    duplicate_entity,
    entity_name,
):
    """Duplicate IDs within an entity collection should be rejected."""

    dataset = create_valid_dataset()

    getattr(dataset, entity_collection).append(duplicate_entity)

    with pytest.raises(ValueError, match=f"Duplicate {entity_name} ID"):
        validate_dataset(dataset)


# Invalid Reference Tests

def test_unknown_department_reference_is_rejected():
    dataset = create_valid_dataset()
    dataset.sections[0].department_id = "UNKNOWN"

    with pytest.raises(ValueError, match="unknown department"):
        validate_dataset(dataset)


def test_unknown_examination_department_is_rejected():
    dataset = create_valid_dataset()
    dataset.examinations[0].department_id = "UNKNOWN"

    with pytest.raises(ValueError, match="unknown department"):
        validate_dataset(dataset)


def test_unknown_student_section_is_rejected():
    dataset = create_valid_dataset()
    dataset.students[0].section_id = "UNKNOWN"

    with pytest.raises(ValueError, match="unknown section"):
        validate_dataset(dataset)


def test_unknown_student_examination_is_rejected():
    dataset = create_valid_dataset()
    dataset.students[0].exam_ids = ["UNKNOWN"]

    with pytest.raises(ValueError, match="unknown examination"):
        validate_dataset(dataset)


def test_unknown_eligible_timeslot_is_rejected():
    dataset = create_valid_dataset()
    dataset.examinations[0].eligible_timeslot_ids = ["UNKNOWN"]

    with pytest.raises(ValueError, match="unknown eligible timeslot"):
        validate_dataset(dataset)


def test_unknown_time_period_is_rejected():
    dataset = create_valid_dataset()
    dataset.timeslots[0].period_id = "UNKNOWN"

    with pytest.raises(ValueError, match="unknown time period"):
        validate_dataset(dataset)


# Multiple Error Tests

def test_multiple_validation_errors_are_reported():
    """The validator should report all detected errors together."""

    dataset = create_valid_dataset()

    dataset.sections[0].department_id = "UNKNOWN_DEPT"
    dataset.students[0].section_id = "UNKNOWN_SECTION"
    dataset.students[0].exam_ids = ["UNKNOWN_EXAM"]

    with pytest.raises(ValueError) as exc_info:
        validate_dataset(dataset)

    error_message = str(exc_info.value)

    assert "unknown department" in error_message
    assert "unknown section" in error_message
    assert "unknown examination" in error_message


def test_mixed_timezone_room_availability_is_rejected():
    dataset = create_valid_dataset()
    dataset.rooms[0].available_intervals = [
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 9, 0),
            end_at=datetime(2027, 1, 10, 12, 0),
        ),
        DateTimeInterval(
            start_at=datetime(
                2027,
                1,
                10,
                13,
                0,
                tzinfo=timezone.utc,
            ),
            end_at=datetime(
                2027,
                1,
                10,
                15,
                0,
                tzinfo=timezone.utc,
            ),
        ),
    ]

    with pytest.raises(ValueError, match="timezone-naive"):
        validate_dataset(dataset)