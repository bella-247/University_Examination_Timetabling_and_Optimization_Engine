from datetime import date, datetime, time, timezone

import pytest
from pydantic import ValidationError

from scheduler.domain.models import (
    DateTimeInterval,
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)


# Department tests

def test_department_creation():
    department = Department(
        id="D001",
        name="Software Engineering",
    )

    assert department.id == "D001"
    assert department.name == "Software Engineering"


# Section tests

def test_section_creation():
    section = Section(
        id="S001",
        name="Section A",
        department_id="D001",
        academic_year=3,
    )

    assert section.id == "S001"
    assert section.name == "Section A"
    assert section.department_id == "D001"
    assert section.academic_year == 3


@pytest.mark.parametrize("academic_year", [0, -1])
def test_section_rejects_non_positive_academic_year(academic_year):
    with pytest.raises(ValidationError):
        Section(
            id="S001",
            name="Section A",
            department_id="D001",
            academic_year=academic_year,
        )


# Student tests

def test_student_creation():
    student = Student(
        id="ST001",
        name="Abel Mekonen",
        section_id="S001",
        exam_ids=["EX001", "EX002"],
    )

    assert student.id == "ST001"
    assert student.name == "Abel Mekonen"
    assert student.section_id == "S001"
    assert student.exam_ids == ["EX001", "EX002"]


def test_student_defaults_to_empty_exam_list():
    student = Student(
        id="ST001",
        name="Abel Mekonen",
        section_id="S001",
    )

    assert student.exam_ids == []


def test_student_rejects_duplicate_exam_ids():
    with pytest.raises(ValidationError):
        Student(
            id="ST001",
            name="Abel Mekonen",
            section_id="S001",
            exam_ids=["EX001", "EX001"],
        )


def test_student_rejects_empty_name():
    with pytest.raises(ValidationError):
        Student(
            id="ST001",
            name="   ",
            section_id="S001",
        )


# Examination tests

def test_examination_creation():
    examination = Examination(
        id="EX001",
        name="Data Structures",
        department_id="D001",
        academic_year=3,
        duration_minutes=120,
        eligible_timeslot_ids=["TS001", "TS002"],
    )

    assert examination.id == "EX001"
    assert examination.name == "Data Structures"
    assert examination.department_id == "D001"
    assert examination.academic_year == 3
    assert examination.duration_minutes == 120
    assert examination.eligible_timeslot_ids == ["TS001", "TS002"]


def test_examination_allows_none_eligible_timeslots():
    examination = Examination(
        id="EX001",
        name="Data Structures",
        department_id="D001",
        academic_year=3,
        duration_minutes=120,
        eligible_timeslot_ids=None,
    )

    assert examination.eligible_timeslot_ids is None


def test_examination_allows_empty_eligible_timeslots():
    examination = Examination(
        id="EX001",
        name="Data Structures",
        department_id="D001",
        academic_year=3,
        duration_minutes=120,
        eligible_timeslot_ids=[],
    )

    assert examination.eligible_timeslot_ids == []


@pytest.mark.parametrize("duration", [0, -1])
def test_examination_rejects_non_positive_duration(duration):
    with pytest.raises(ValidationError):
        Examination(
            id="EX001",
            name="Data Structures",
            department_id="D001",
            academic_year=3,
            duration_minutes=duration,
        )


def test_examination_rejects_duplicate_eligible_timeslot_ids():
    with pytest.raises(ValidationError):
        Examination(
            id="EX001",
            name="Data Structures",
            department_id="D001",
            academic_year=3,
            duration_minutes=120,
            eligible_timeslot_ids=["TS001", "TS001"],
        )


# TimePeriod tests

def test_time_period_creation():
    period = TimePeriod(
        id="TP001",
        name="Morning",
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    assert period.id == "TP001"
    assert period.name == "Morning"
    assert period.start_time == time(9, 0)
    assert period.end_time == time(12, 0)


def test_time_period_rejects_end_before_start():
    with pytest.raises(ValidationError):
        TimePeriod(
            id="TP001",
            name="Morning",
            start_time=time(12, 0),
            end_time=time(9, 0),
        )


def test_time_period_rejects_equal_times():
    with pytest.raises(ValidationError):
        TimePeriod(
            id="TP001",
            name="Morning",
            start_time=time(9, 0),
            end_time=time(9, 0),
        )


def test_time_period_rejects_timezone_aware_times():
    with pytest.raises(ValidationError):
        TimePeriod(
            id="TP001",
            name="Morning",
            start_time=time(9, 0, tzinfo=timezone.utc),
            end_time=time(12, 0),
        )


def test_time_period_is_immutable():
    period = TimePeriod(
        id="TP001",
        name="Morning",
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    with pytest.raises(ValidationError):
        period.name = "Afternoon"


# Timeslot tests

def test_timeslot_creation():
    timeslot = Timeslot(
        id="TS001",
        date=date(2027, 1, 10),
        period_id="TP001",
    )

    assert timeslot.id == "TS001"
    assert timeslot.date == date(2027, 1, 10)
    assert timeslot.period_id == "TP001"


# DateTimeInterval tests

def test_datetime_interval_creation():
    interval = DateTimeInterval(
        start_at=datetime(2027, 1, 10, 9, 0),
        end_at=datetime(2027, 1, 10, 12, 0),
    )

    assert interval.start_at == datetime(2027, 1, 10, 9, 0)
    assert interval.end_at == datetime(2027, 1, 10, 12, 0)


def test_datetime_interval_rejects_end_before_start():
    with pytest.raises(ValidationError):
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 12, 0),
            end_at=datetime(2027, 1, 10, 9, 0),
        )


def test_datetime_interval_rejects_equal_times():
    with pytest.raises(ValidationError):
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 9, 0),
            end_at=datetime(2027, 1, 10, 9, 0),
        )


def test_datetime_interval_rejects_inconsistent_timezone_awareness():
    with pytest.raises(ValidationError):
        DateTimeInterval(
            start_at=datetime(
                2027, 1, 10, 9, 0, tzinfo=timezone.utc
            ),
            end_at=datetime(2027, 1, 10, 12, 0),
        )


# Room tests

def test_room_creation():
    room = Room(
        id="R001",
        name="Room A",
        physical_capacity=60,
        available_intervals=[
            DateTimeInterval(
                start_at=datetime(2027, 1, 10, 8, 0),
                end_at=datetime(2027, 1, 10, 17, 0),
            )
        ],
    )

    assert room.id == "R001"
    assert room.name == "Room A"
    assert room.physical_capacity == 60
    assert len(room.available_intervals) == 1


def test_room_allows_none_available_intervals():
    room = Room(
        id="R001",
        name="Room A",
        physical_capacity=60,
        available_intervals=None,
    )

    assert room.available_intervals is None


def test_room_allows_empty_available_intervals():
    room = Room(
        id="R001",
        name="Room A",
        physical_capacity=60,
        available_intervals=[],
    )

    assert room.available_intervals == []


@pytest.mark.parametrize("capacity", [0, -1])
def test_room_rejects_non_positive_capacity(capacity):
    with pytest.raises(ValidationError):
        Room(
            id="R001",
            name="Room A",
            physical_capacity=capacity,
        )


# Shared validation tests

@pytest.mark.parametrize("identifier", ["", "   "])
def test_entities_reject_empty_identifiers(identifier):
    with pytest.raises(ValidationError):
        Department(
            id=identifier,
            name="Software Engineering",
        )


@pytest.mark.parametrize("model_data", [
    {
        "id": "D001",
        "name": "   ",
    },
    {
        "id": "R001",
        "name": "   ",
        "physical_capacity": 60,
    },
])
def test_entities_reject_empty_names(model_data):
    model = (
        Department
        if "physical_capacity" not in model_data
        else Room
    )

    with pytest.raises(ValidationError):
        model(**model_data)


def test_entities_reject_unknown_fields():
    with pytest.raises(ValidationError):
        Student.model_validate(
            {
                "id": "ST001",
                "name": "Abel Mekonen",
                "section_id": "S001",
                "unknown_field": "unexpected",
            }
        )