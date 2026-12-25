from datetime import date, time

import pytest

from scheduler.domain.models import (
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)
from scheduler.services.dataset_editor import (
    add_department,
    add_examination,
    add_room,
    add_section,
    add_student,
    add_time_period,
    add_timeslot,
    delete_department,
    delete_examination,
    delete_room,
    delete_section,
    delete_student,
    delete_time_period,
    delete_timeslot,
    update_examination,
    update_room,
    update_student,
)
from tests.helpers import basic_dataset


def test_room_crud():
    ds = basic_dataset()
    added = add_room(ds, Room(id="R_NEW", name="Hall B", physical_capacity=40))
    assert any(r.id == "R_NEW" for r in added.rooms)

    with pytest.raises(ValueError, match="already exists"):
        add_room(added, Room(id="R_NEW", name="Dup", physical_capacity=20))

    updated = update_room(
        added, Room(id="R_NEW", name="Hall B2", physical_capacity=60)
    )
    room_obj = next(r for r in updated.rooms if r.id == "R_NEW")
    assert room_obj.name == "Hall B2"
    assert room_obj.physical_capacity == 60

    removed = delete_room(updated, "R_NEW")
    assert not any(r.id == "R_NEW" for r in removed.rooms)


def test_examination_delete_blocks_or_cascades_enrollments():
    ds = basic_dataset()
    with pytest.raises(ValueError, match="enrolled"):
        delete_examination(ds, "EX1")

    cascaded = delete_examination(ds, "EX1", cascade_enrollments=True)
    assert not any(e.id == "EX1" for e in cascaded.examinations)
    assert all("EX1" not in s.exam_ids for s in cascaded.students)


def test_examination_and_student_crud():
    ds = basic_dataset()
    new_exam = Examination(
        id="EX_NEW",
        name="New Exam",
        duration_minutes=60,
        department_id=ds.departments[0].id,
        academic_year=ds.sections[0].academic_year,
    )
    ds = add_examination(ds, new_exam)
    ds = update_examination(
        ds,
        new_exam.model_copy(update={"name": "Updated Exam"}),
    )
    assert next(e for e in ds.examinations if e.id == "EX_NEW").name == "Updated Exam"

    new_student = Student(
        id="ST_NEW",
        name="New Student",
        section_id=ds.sections[0].id,
        exam_ids=["EX_NEW"],
    )
    ds = add_student(ds, new_student)
    ds = update_student(
        ds,
        new_student.model_copy(update={"name": "Updated Student"}),
    )
    assert next(s for s in ds.students if s.id == "ST_NEW").name == "Updated Student"
    ds = delete_student(ds, "ST_NEW")
    assert not any(s.id == "ST_NEW" for s in ds.students)


def test_department_section_and_time_referential_integrity():
    ds = basic_dataset()
    with pytest.raises(ValueError, match="referenced by"):
        delete_department(ds, ds.departments[0].id)
    with pytest.raises(ValueError, match="belong to it"):
        delete_section(ds, ds.sections[0].id)
    with pytest.raises(ValueError, match="referenced by"):
        delete_time_period(ds, ds.time_periods[0].id)

    ds = add_department(ds, Department(id="D_TEMP", name="Temp"))
    ds = add_section(
        ds,
        Section(id="SEC_TEMP", name="Temp", department_id="D_TEMP", academic_year=1),
    )
    ds = delete_section(ds, "SEC_TEMP")
    ds = delete_department(ds, "D_TEMP")

    ds = add_time_period(
        ds,
        TimePeriod(
            id="P_TEMP",
            name="Evening",
            start_time=time(17, 0),
            end_time=time(19, 0),
        ),
    )
    ds = add_timeslot(
        ds,
        Timeslot(id="TS_TEMP", date=date(2027, 1, 20), period_id="P_TEMP"),
    )
    with pytest.raises(ValueError, match="referenced by"):
        delete_time_period(ds, "P_TEMP")
    ds = delete_timeslot(ds, "TS_TEMP")
    ds = delete_time_period(ds, "P_TEMP")
    assert not any(p.id == "P_TEMP" for p in ds.time_periods)
