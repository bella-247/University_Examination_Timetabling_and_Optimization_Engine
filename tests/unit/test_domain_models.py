
from datetime import date, time

import pytest
from pydantic import ValidationError

from scheduler.domain.models import Exam, Room, Student, Timeslot


# -------------------------
# Student tests
# -------------------------

def test_student_creation():
    student = Student(
        id="S001",
        name="Abel Mekonen",
        exam_ids=["EX001", "EX002"],
    )

    assert student.id == "S001"
    assert student.name == "Abel Mekonen"
    assert student.exam_ids == ["EX001", "EX002"]


def test_student_defaults_to_empty_exam_list():
    student = Student(
        id="S001",
        name="Abel Mekonen",
    )

    assert student.exam_ids == []


def test_student_rejects_duplicate_exam_ids():
    with pytest.raises(ValidationError):
        Student(
            id="S001",
            name="Abel Mekonen",
            exam_ids=["EX001", "EX001"],
        )


def test_student_rejects_empty_name():
    with pytest.raises(ValidationError):
        Student(
            id="S001",
            name="   ",
        )


# -------------------------
# Exam tests
# -------------------------

def test_exam_creation():
    exam = Exam(
        id="EX001",
        name="Data Structures",
        duration_minutes=120,
        eligible_slot_ids=["T001", "T002"],
    )

    assert exam.id == "EX001"
    assert exam.name == "Data Structures"
    assert exam.duration_minutes == 120
    assert exam.eligible_slot_ids == ["T001", "T002"]


def test_exam_allows_none_eligible_slots():
    exam = Exam(
        id="EX001",
        name="Data Structures",
        duration_minutes=120,
        eligible_slot_ids=None,
    )

    assert exam.eligible_slot_ids is None


def test_exam_allows_empty_eligible_slots():
    exam = Exam(
        id="EX001",
        name="Data Structures",
        duration_minutes=120,
        eligible_slot_ids=[],
    )

    assert exam.eligible_slot_ids == []


@pytest.mark.parametrize("duration", [0, -1])
def test_exam_rejects_non_positive_duration(duration):
    with pytest.raises(ValidationError):
        Exam(
            id="EX001",
            name="Data Structures",
            duration_minutes=duration,
        )


def test_exam_rejects_duplicate_eligible_slot_ids():
    with pytest.raises(ValidationError):
        Exam(
            id="EX001",
            name="Data Structures",
            duration_minutes=120,
            eligible_slot_ids=["T001", "T001"],
        )


# -------------------------
# Room tests
# -------------------------

def test_room_creation():
    room = Room(
        id="R001",
        name="Room A",
        capacity=60,
        available_slot_ids=["T001", "T002"],
    )

    assert room.id == "R001"
    assert room.name == "Room A"
    assert room.capacity == 60
    assert room.available_slot_ids == ["T001", "T002"]


def test_room_allows_none_available_slots():
    room = Room(
        id="R001",
        name="Room A",
        capacity=60,
        available_slot_ids=None,
    )

    assert room.available_slot_ids is None


def test_room_allows_empty_available_slots():
    room = Room(
        id="R001",
        name="Room A",
        capacity=60,
        available_slot_ids=[],
    )

    assert room.available_slot_ids == []


@pytest.mark.parametrize("capacity", [0, -1])
def test_room_rejects_non_positive_capacity(capacity):
    with pytest.raises(ValidationError):
        Room(
            id="R001",
            name="Room A",
            capacity=capacity,
        )


def test_room_rejects_duplicate_available_slot_ids():
    with pytest.raises(ValidationError):
        Room(
            id="R001",
            name="Room A",
            capacity=60,
            available_slot_ids=["T001", "T001"],
        )


# -------------------------
# Timeslot tests
# -------------------------

def test_timeslot_creation():
    timeslot = Timeslot(
        id="T001",
        date=date(2027, 1, 10),
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    assert timeslot.id == "T001"
    assert timeslot.date == date(2027, 1, 10)
    assert timeslot.start_time == time(9, 0)
    assert timeslot.end_time == time(12, 0)


def test_timeslot_rejects_end_time_before_start_time():
    with pytest.raises(ValidationError):
        Timeslot(
            id="T001",
            date=date(2027, 1, 10),
            start_time=time(12, 0),
            end_time=time(9, 0),
        )


def test_timeslot_rejects_equal_start_and_end_times():
    with pytest.raises(ValidationError):
        Timeslot(
            id="T001",
            date=date(2027, 1, 10),
            start_time=time(9, 0),
            end_time=time(9, 0),
        )


# -------------------------
# Shared validation tests
# -------------------------

@pytest.mark.parametrize("identifier", ["", "   "])
def test_entities_reject_empty_identifiers(identifier):
    with pytest.raises(ValidationError):
        Student(
            id=identifier,
            name="Abel Mekonen",
        )


def test_exam_rejects_empty_name():
    with pytest.raises(ValidationError):
        Exam(
            id="EX001",
            name="   ",
            duration_minutes=120,
        )


def test_room_rejects_empty_name():
    with pytest.raises(ValidationError):
        Room(
            id="R001",
            name="   ",
            capacity=60,
        )


def test_entities_reject_unknown_fields():
    with pytest.raises(ValidationError):
        Student.model_validate(
            {
                "id": "S001",
                "name": "Abel Mekonen",
                "unknown_field": "unexpected",
            }
        )
