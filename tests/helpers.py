from datetime import date, time

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)
from scheduler.preparation.problem_builder import (
    SchedulingProblem,
    build_scheduling_problem,
)


def exam(
    exam_id: str = "EX1",
    duration_minutes: int = 120,
    eligible_timeslot_ids: list[str] | None = None,
    department_id: str = "D1",
    academic_year: int = 1,
) -> Examination:
    return Examination(
        id=exam_id,
        name=f"Exam {exam_id}",
        department_id=department_id,
        academic_year=academic_year,
        duration_minutes=duration_minutes,
        eligible_timeslot_ids=eligible_timeslot_ids,
    )


def room(
    room_id: str = "R1",
    physical_capacity: int = 10,
    available_intervals=None,
) -> Room:
    return Room(
        id=room_id,
        name=f"Room {room_id}",
        physical_capacity=physical_capacity,
        available_intervals=available_intervals,
    )


def student(student_id: str, exam_ids: list[str], section_id: str = "S1") -> Student:
    return Student(
        id=student_id,
        name=f"Student {student_id}",
        section_id=section_id,
        exam_ids=exam_ids,
    )


def make_dataset(
    examinations: list[Examination],
    rooms: list[Room],
    students: list[Student],
    sections: list[Section] | None = None,
    timeslots: list[Timeslot] | None = None,
    periods: list[TimePeriod] | None = None,
) -> Dataset:
    departments = [Department(id="D1", name="Department 1")]
    if sections is None:
        sections = [
            Section(
                id="S1",
                name="Section 1",
                department_id="D1",
                academic_year=1,
            )
        ]
    if periods is None:
        periods = [
            TimePeriod(
                id="P1",
                name="Morning",
                start_time=time(9, 0),
                end_time=time(12, 0),
            ),
            TimePeriod(
                id="P2",
                name="Afternoon",
                start_time=time(13, 0),
                end_time=time(16, 0),
            ),
        ]
    if timeslots is None:
        timeslots = [
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            Timeslot(id="TS3", date=date(2027, 1, 11), period_id="P1"),
            Timeslot(id="TS4", date=date(2027, 1, 11), period_id="P2"),
        ]
    return Dataset(
        departments=departments,
        sections=sections,
        students=students,
        examinations=examinations,
        rooms=rooms,
        time_periods=periods,
        timeslots=timeslots,
    )


def basic_dataset() -> Dataset:
    return make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10)],
        students=[
            student("ST1", ["EX1", "EX2"]),
            student("ST2", ["EX1"]),
            student("ST3", ["EX2"]),
        ],
    )


def basic_problem(capacity_factor: float = 0.5) -> SchedulingProblem:
    return build_scheduling_problem(
        basic_dataset(),
        capacity_factor=capacity_factor,
    )
