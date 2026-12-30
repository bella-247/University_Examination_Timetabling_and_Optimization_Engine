from scheduler.data.validator import validate_dataset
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


def _replace(dataset: Dataset, **updates) -> Dataset:
    updated = dataset.model_copy(update=updates)
    return validate_dataset(updated)


def add_room(dataset: Dataset, room: Room) -> Dataset:
    if any(r.id == room.id for r in dataset.rooms):
        raise ValueError(f"Room '{room.id}' already exists.")
    return _replace(dataset, rooms=[*dataset.rooms, room])


def update_room(dataset: Dataset, room: Room) -> Dataset:
    if not any(r.id == room.id for r in dataset.rooms):
        raise ValueError(f"Room '{room.id}' does not exist.")
    rooms = [room if r.id == room.id else r for r in dataset.rooms]
    return _replace(dataset, rooms=rooms)


def delete_room(dataset: Dataset, room_id: str) -> Dataset:
    if not any(r.id == room_id for r in dataset.rooms):
        raise ValueError(f"Room '{room_id}' does not exist.")
    rooms = [r for r in dataset.rooms if r.id != room_id]
    return _replace(dataset, rooms=rooms)


def add_examination(dataset: Dataset, exam: Examination) -> Dataset:
    if any(e.id == exam.id for e in dataset.examinations):
        raise ValueError(f"Examination '{exam.id}' already exists.")
    return _replace(dataset, examinations=[*dataset.examinations, exam])


def update_examination(dataset: Dataset, exam: Examination) -> Dataset:
    if not any(e.id == exam.id for e in dataset.examinations):
        raise ValueError(f"Examination '{exam.id}' does not exist.")
    exams = [exam if e.id == exam.id else e for e in dataset.examinations]
    return _replace(dataset, examinations=exams)


def delete_examination(
    dataset: Dataset,
    exam_id: str,
    *,
    cascade_enrollments: bool = False,
) -> Dataset:
    if not any(e.id == exam_id for e in dataset.examinations):
        raise ValueError(f"Examination '{exam_id}' does not exist.")
    enrolled = [s.id for s in dataset.students if exam_id in s.exam_ids]
    if enrolled and not cascade_enrollments:
        raise ValueError(
            f"Cannot delete examination '{exam_id}' because {len(enrolled)} "
            "student(s) are enrolled. Enable cascade to remove enrollments."
        )
    students = [
        s.model_copy(
            update={"exam_ids": [eid for eid in s.exam_ids if eid != exam_id]}
        )
        if exam_id in s.exam_ids
        else s
        for s in dataset.students
    ]
    exams = [e for e in dataset.examinations if e.id != exam_id]
    return _replace(dataset, examinations=exams, students=students)


def add_student(dataset: Dataset, student: Student) -> Dataset:
    if any(s.id == student.id for s in dataset.students):
        raise ValueError(f"Student '{student.id}' already exists.")
    return _replace(dataset, students=[*dataset.students, student])


def update_student(dataset: Dataset, student: Student) -> Dataset:
    if not any(s.id == student.id for s in dataset.students):
        raise ValueError(f"Student '{student.id}' does not exist.")
    students = [student if s.id == student.id else s for s in dataset.students]
    return _replace(dataset, students=students)


def delete_student(dataset: Dataset, student_id: str) -> Dataset:
    if not any(s.id == student_id for s in dataset.students):
        raise ValueError(f"Student '{student_id}' does not exist.")
    students = [s for s in dataset.students if s.id != student_id]
    return _replace(dataset, students=students)


def add_section(dataset: Dataset, section: Section) -> Dataset:
    if any(s.id == section.id for s in dataset.sections):
        raise ValueError(f"Section '{section.id}' already exists.")
    return _replace(dataset, sections=[*dataset.sections, section])


def update_section(dataset: Dataset, section: Section) -> Dataset:
    if not any(item.id == section.id for item in dataset.sections):
        raise ValueError(f"Section '{section.id}' does not exist.")
    sections = [
        section if item.id == section.id else item
        for item in dataset.sections
    ]
    return _replace(dataset, sections=sections)


def delete_section(dataset: Dataset, section_id: str) -> Dataset:
    if not any(s.id == section_id for s in dataset.sections):
        raise ValueError(f"Section '{section_id}' does not exist.")
    dependent = [s.id for s in dataset.students if s.section_id == section_id]
    if dependent:
        raise ValueError(
            f"Cannot delete section '{section_id}' because {len(dependent)} "
            "student(s) belong to it."
        )
    sections = [s for s in dataset.sections if s.id != section_id]
    return _replace(dataset, sections=sections)


def add_department(dataset: Dataset, department: Department) -> Dataset:
    if any(d.id == department.id for d in dataset.departments):
        raise ValueError(f"Department '{department.id}' already exists.")
    return _replace(dataset, departments=[*dataset.departments, department])


def update_department(dataset: Dataset, department: Department) -> Dataset:
    if not any(item.id == department.id for item in dataset.departments):
        raise ValueError(f"Department '{department.id}' does not exist.")
    departments = [
        department if item.id == department.id else item
        for item in dataset.departments
    ]
    return _replace(dataset, departments=departments)


def delete_department(dataset: Dataset, department_id: str) -> Dataset:
    if not any(d.id == department_id for d in dataset.departments):
        raise ValueError(f"Department '{department_id}' does not exist.")
    dep_sections = [
        s.id for s in dataset.sections if s.department_id == department_id
    ]
    dep_exams = [
        e.id for e in dataset.examinations if e.department_id == department_id
    ]
    if dep_sections or dep_exams:
        raise ValueError(
            f"Cannot delete department '{department_id}' because it is "
            f"referenced by {len(dep_sections)} section(s) and "
            f"{len(dep_exams)} examination(s)."
        )
    departments = [d for d in dataset.departments if d.id != department_id]
    return _replace(dataset, departments=departments)


def add_time_period(dataset: Dataset, period: TimePeriod) -> Dataset:
    if any(p.id == period.id for p in dataset.time_periods):
        raise ValueError(f"Time period '{period.id}' already exists.")
    return _replace(dataset, time_periods=[*dataset.time_periods, period])


def update_time_period(dataset: Dataset, period: TimePeriod) -> Dataset:
    if not any(item.id == period.id for item in dataset.time_periods):
        raise ValueError(f"Time period '{period.id}' does not exist.")
    references = [
        item.id for item in dataset.timeslots if item.period_id == period.id
    ]
    if references:
        raise ValueError(
            f"Cannot update time period '{period.id}' because it is used by "
            f"{len(references)} timeslot(s). Update or remove those timeslots "
            "first."
        )
    periods = [
        period if item.id == period.id else item
        for item in dataset.time_periods
    ]
    return _replace(dataset, time_periods=periods)


def delete_time_period(dataset: Dataset, period_id: str) -> Dataset:
    if not any(p.id == period_id for p in dataset.time_periods):
        raise ValueError(f"Time period '{period_id}' does not exist.")
    refs = [t.id for t in dataset.timeslots if t.period_id == period_id]
    if refs:
        raise ValueError(
            f"Cannot delete time period '{period_id}' because it is "
            f"referenced by {len(refs)} timeslot(s)."
        )
    periods = [p for p in dataset.time_periods if p.id != period_id]
    return _replace(dataset, time_periods=periods)


def add_timeslot(dataset: Dataset, timeslot: Timeslot) -> Dataset:
    if any(t.id == timeslot.id for t in dataset.timeslots):
        raise ValueError(f"Timeslot '{timeslot.id}' already exists.")
    return _replace(dataset, timeslots=[*dataset.timeslots, timeslot])


def update_timeslot(dataset: Dataset, timeslot: Timeslot) -> Dataset:
    if not any(item.id == timeslot.id for item in dataset.timeslots):
        raise ValueError(f"Timeslot '{timeslot.id}' does not exist.")
    timeslots = [
        timeslot if item.id == timeslot.id else item
        for item in dataset.timeslots
    ]
    return _replace(dataset, timeslots=timeslots)


def delete_timeslot(dataset: Dataset, timeslot_id: str) -> Dataset:
    if not any(t.id == timeslot_id for t in dataset.timeslots):
        raise ValueError(f"Timeslot '{timeslot_id}' does not exist.")
    timeslots = [t for t in dataset.timeslots if t.id != timeslot_id]
    return _replace(dataset, timeslots=timeslots)
