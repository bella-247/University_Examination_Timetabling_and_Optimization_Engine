import random
from datetime import date, time, timedelta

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


def generate_synthetic_dataset(
    department_count: int = 3,
    sections_per_department: int = 2,
    students_per_section: int = 50,
    examinations_per_department: int = 5,
    room_count: int = 5,
    scheduling_days: int = 5,
    seed: int = 21,
) -> Dataset:
    """
    Generate a reproducible synthetic examination dataset.

    Time Complexity: O(N + S + E + R + T)
    Space Complexity: O(N + S + E + R + T)

    Where:
        N = number of students
        S = number of sections
        E = number of examinations
        R = number of rooms
        T = number of timeslots
    """
    _validate_generation_parameters(
        department_count,
        sections_per_department,
        students_per_section,
        examinations_per_department,
        room_count,
        scheduling_days,
    )

    rng = random.Random(seed)

    departments = _generate_departments(department_count)
    sections = _generate_sections(
        departments,
        sections_per_department,
    )
    examinations = _generate_examinations(
        departments,
        examinations_per_department,
    )
    students = _generate_students(
        sections,
        examinations,
        students_per_section,
        rng,
    )
    time_periods = _generate_time_periods()
    timeslots = _generate_timeslots(
        time_periods,
        scheduling_days,
    )
    rooms = _generate_rooms(room_count)

    return Dataset(
        departments=departments,
        sections=sections,
        students=students,
        examinations=examinations,
        rooms=rooms,
        time_periods=time_periods,
        timeslots=timeslots,
    )


def _validate_generation_parameters(
    department_count: int,
    sections_per_department: int,
    students_per_section: int,
    examinations_per_department: int,
    room_count: int,
    scheduling_days: int,
) -> None:
    """Validate synthetic generation parameters."""
    parameters = {
        "department_count": department_count,
        "sections_per_department": sections_per_department,
        "students_per_section": students_per_section,
        "examinations_per_department": examinations_per_department,
        "room_count": room_count,
        "scheduling_days": scheduling_days,
    }

    for name, value in parameters.items():
        if value <= 0:
            raise ValueError(f"{name} must be greater than zero.")


def _generate_departments(count: int) -> list[Department]:
    """Generate academic departments."""
    return [
        Department(
            id=f"D{i:03}",
            name=f"Department {i}",
        )
        for i in range(1, count + 1)
    ]


def _generate_sections(
    departments: list[Department],
    sections_per_department: int,
) -> list[Section]:
    """Generate sections belonging to each department."""
    sections = []

    for department in departments:
        for number in range(1, sections_per_department + 1):
            sections.append(
                Section(
                    id=f"{department.id}-S{number:03}",
                    name=f"Section {number}",
                    department_id=department.id,
                    academic_year=3,
                )
            )

    return sections


def _generate_examinations(
    departments: list[Department],
    examinations_per_department: int,
) -> list[Examination]:
    """Generate examinations belonging to each department."""
    examinations = []

    for department in departments:
        for number in range(1, examinations_per_department + 1):
            examinations.append(
                Examination(
                    id=f"{department.id}-EX{number:03}",
                    name=f"Examination {number}",
                    department_id=department.id,
                    academic_year=3,
                    duration_minutes=120,
                )
            )

    return examinations


def _generate_students(
    sections: list[Section],
    examinations: list[Examination],
    students_per_section: int,
    rng: random.Random,
) -> list[Student]:
    """Generate students and their examination enrollments."""
    students = []
    examinations_by_department = _group_examinations_by_department(
        examinations
    )

    for section in sections:
        department_examinations = examinations_by_department[
            section.department_id
        ]

        for number in range(1, students_per_section + 1):
            enrolled_examinations = rng.sample(
                department_examinations,
                k=len(department_examinations),
            )

            students.append(
                Student(
                    id=f"{section.id}-ST{number:04}",
                    name=f"Student {number}",
                    section_id=section.id,
                    exam_ids=[
                        examination.id
                        for examination in enrolled_examinations
                    ],
                )
            )

    return students


def _group_examinations_by_department(
    examinations: list[Examination],
) -> dict[str, list[Examination]]:
    """Group examinations by their department ID."""
    grouped = {}

    for examination in examinations:
        grouped.setdefault(
            examination.department_id,
            [],
        ).append(examination)

    return grouped


def _generate_time_periods() -> list[TimePeriod]:
    """Generate reusable daily examination periods."""
    return [
        TimePeriod(
            id=f"TP{i:03}",
            name=name,
            start_time=start,
            end_time=end,
        )
        for i, (name, start, end) in enumerate(
            [
                ("Morning", time(9, 0), time(12, 0)),
                ("Afternoon", time(13, 0), time(16, 0)),
            ],
            start=1,
        )
    ]


def _generate_timeslots(
    time_periods: list[TimePeriod],
    scheduling_days: int,
) -> list[Timeslot]:
    """Generate dated occurrences of examination periods."""
    start_date = date(2027, 1, 10)
    timeslots = []

    for day in range(scheduling_days):
        current_date = start_date + timedelta(days=day)

        for period in time_periods:
            timeslots.append(
                Timeslot(
                    id=f"TS{len(timeslots) + 1:03}",
                    date=current_date,
                    period_id=period.id,
                )
            )

    return timeslots


def _generate_rooms(count: int) -> list[Room]:
    """Generate physical examination rooms."""
    return [
        Room(
            id=f"R{i:03}",
            name=f"Room {i}",
            physical_capacity=60,
        )
        for i in range(1, count + 1)
    ]