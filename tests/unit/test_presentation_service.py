from datetime import date, time

import pytest

from scheduler.algorithms import run_dsatur
from scheduler.domain.models import (
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)
from scheduler.domain.dataset import Dataset
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.preparation import build_scheduling_problem
from scheduler.services.presentation_service import (
    build_cohort_membership_views,
    build_exam_section_map,
    build_room_occupancy_timeline,
    build_section_membership_views,
    build_time_period_status_views,
    build_timetable_groupings,
)
from scheduler.ui.formatting import (
    cohort_membership_dataframe,
    room_occupancy_dataframe,
    section_membership_dataframe,
    time_period_status_dataframe,
    timetable_dataframe,
)
from tests.helpers import basic_problem


def membership_problem():
    dataset = Dataset(
        departments=[
            Department(id="D1", name="Computing"),
            Department(id="D2", name="Mathematics"),
        ],
        sections=[
            Section(id="S1", name="A", department_id="D1", academic_year=1),
            Section(id="S2", name="B", department_id="D1", academic_year=1),
            Section(id="S3", name="C", department_id="D1", academic_year=2),
            Section(id="S4", name="D", department_id="D2", academic_year=1),
        ],
        students=[
            Student(id="ST1", name="One", section_id="S1", exam_ids=["EX1"]),
            Student(id="ST2", name="Two", section_id="S2", exam_ids=["EX1"]),
            Student(id="ST3", name="Three", section_id="S3", exam_ids=["EX2"]),
            Student(id="ST4", name="Four", section_id="S4", exam_ids=["EX3"]),
        ],
        examinations=[
            Examination(
                id="EX1",
                name="Exam 1",
                department_id="D1",
                academic_year=1,
                duration_minutes=120,
            ),
            Examination(
                id="EX2",
                name="Exam 2",
                department_id="D1",
                academic_year=2,
                duration_minutes=120,
            ),
            Examination(
                id="EX3",
                name="Exam 3",
                department_id="D2",
                academic_year=1,
                duration_minutes=120,
            ),
            Examination(
                id="EX4",
                name="Zero Enrollment",
                department_id="D2",
                academic_year=1,
                duration_minutes=120,
            ),
        ],
        rooms=[Room(id="R1", name="Room 1", physical_capacity=20)],
        time_periods=[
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
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
        ],
    )
    return build_scheduling_problem(dataset)


def test_cohort_and_section_membership_views_derive_read_only_membership():
    problem = membership_problem()
    cohorts = {
        (view.department_id, view.academic_year): view
        for view in build_cohort_membership_views(problem.dataset)
    }
    assert cohorts[("D1", 1)].section_ids == ("S1", "S2")
    assert cohorts[("D1", 1)].student_ids == ("ST1", "ST2")
    assert cohorts[("D1", 1)].examination_ids == ("EX1",)
    assert cohorts[("D1", 1)].cohort_key == ("D1", 1)
    assert cohorts[("D1", 2)].examination_ids == ("EX2",)
    assert cohorts[("D2", 1)].examination_ids == ("EX3", "EX4")

    sections = {
        view.section_id: view
        for view in build_section_membership_views(problem.dataset)
    }
    assert sections["S1"].student_ids == ("ST1",)
    assert sections["S1"].examination_ids == ("EX1",)
    assert sections["S2"].examination_ids == ("EX1",)
    assert sections["S4"].examination_ids == ("EX3",)
    assert not cohort_membership_dataframe(problem.dataset).empty
    assert not section_membership_dataframe(problem.dataset).empty


def test_referenced_period_status_reports_immutability_and_resolved_intervals():
    problem = membership_problem()
    statuses = {
        view.period_id: view
        for view in build_time_period_status_views(problem.dataset)
    }
    assert statuses["P1"].referenced
    assert statuses["P1"].immutable
    assert statuses["P1"].status == "REFERENCED_IMMUTABLE"
    assert statuses["P1"].timeslot_ids == ("TS1",)
    assert statuses["P1"].resolved_interval_count == 1
    assert statuses["P1"].earliest_start.isoformat() == "2027-01-10T09:00:00"
    assert statuses["P1"].latest_end.isoformat() == "2027-01-10T12:00:00"
    assert statuses["P2"].referenced
    frame = time_period_status_dataframe(problem.dataset)
    assert list(frame["Status"]) == [
        "REFERENCED_IMMUTABLE",
        "REFERENCED_IMMUTABLE",
    ]


def test_unreferenced_period_is_reported_separately():
    problem = membership_problem()
    dataset = problem.dataset.model_copy(
        update={
            "time_periods": [
                *problem.dataset.time_periods,
                TimePeriod(
                    id="P3",
                    name="Evening",
                    start_time=time(17, 0),
                    end_time=time(19, 0),
                ),
            ]
        }
    )
    statuses = {
        view.period_id: view
        for view in build_time_period_status_views(dataset)
    }
    assert not statuses["P3"].referenced
    assert not statuses["P3"].immutable
    assert statuses["P3"].status == "UNREFERENCED"
    assert statuses["P3"].resolved_interval_count == 0
    assert statuses["P3"].earliest_start is None


def test_room_occupancy_timeline_reports_actual_intervals_overlaps_and_capacity():
    problem = basic_problem()
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS3"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),
            ),
        },
    )
    timeline = build_room_occupancy_timeline(problem, timetable)
    assert len(timeline) == 2
    first, second = timeline
    assert first.room_id == "R1"
    assert first.examination_id == "EX1"
    assert first.timeslot_id == "TS1"
    assert first.date == date(2027, 1, 10)
    assert first.start_at.isoformat() == "2027-01-10T09:00:00"
    assert first.end_at.isoformat() == "2027-01-10T11:00:00"
    assert first.student_count == 2
    assert first.usable_capacity == 5
    assert first.room_peak_students == 2
    assert first.within_usable_capacity
    assert first.overlapping_examination_ids == ()
    assert second.overlapping_examination_ids == ()
    frame = room_occupancy_dataframe(problem, timetable)
    assert list(frame["Exam ID"]) == ["EX1", "EX2"]
    assert frame["Within usable capacity"].all()


def test_room_occupancy_timeline_reports_overlap_in_shared_room():
    problem = build_scheduling_problem(
        membership_problem().dataset.model_copy(
            update={
                "students": [
                    Student(id="ST1", name="One", section_id="S1", exam_ids=["EX1"]),
                    Student(id="ST2", name="Two", section_id="S2", exam_ids=["EX1"]),
                    Student(id="ST3", name="Three", section_id="S2", exam_ids=["EX2"]),
                ],
                "examinations": [
                    Examination(
                        id="EX1",
                        name="Exam 1",
                        department_id="D1",
                        academic_year=1,
                        duration_minutes=120,
                    ),
                    Examination(
                        id="EX2",
                        name="Exam 2",
                        department_id="D1",
                        academic_year=1,
                        duration_minutes=120,
                    ),
                ],
                "timeslots": [
                    Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
                ],
            }
        ),
        capacity_factor=0.5,
    )
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST3",)),
            ),
        },
    )
    timeline = build_room_occupancy_timeline(problem, timetable)
    assert [entry.examination_id for entry in timeline] == ["EX1", "EX2"]
    assert timeline[0].overlapping_examination_ids == ("EX2",)
    assert timeline[1].overlapping_examination_ids == ("EX1",)
    assert timeline[0].room_peak_students == 3
    assert timeline[0].usable_capacity == 10
    assert timeline[0].within_usable_capacity


def test_timetable_groupings_and_enriched_dataframe():
    problem = membership_problem()
    cohort_groups = {
        grouping.label: grouping.examination_ids
        for grouping in build_timetable_groupings(problem, "cohort")
    }
    assert cohort_groups == {
        "D1 / Year 1": ("EX1",),
        "D1 / Year 2": ("EX2",),
        "D2 / Year 1": ("EX3", "EX4"),
    }
    section_groups = {
        grouping.label: grouping.examination_ids
        for grouping in build_timetable_groupings(problem, "section")
    }
    assert section_groups["S1 (D1 / Year 1)"] == ("EX1",)
    assert section_groups["S2 (D1 / Year 1)"] == ("EX1",)
    assert section_groups["S3 (D1 / Year 2)"] == ("EX2",)
    assert section_groups["S4 (D2 / Year 1)"] == ("EX3", "EX4")
    assert build_exam_section_map(problem)["EX1"] == ("S1", "S2")
    with pytest.raises(ValueError, match="cohort"):
        build_timetable_groupings(problem, "room")

    basic = basic_problem()
    result = run_dsatur(basic)
    frame = timetable_dataframe(basic, result.timetable)
    assert list(frame["Cohort"]) == ["D1 / Year 1", "D1 / Year 1"]
    assert list(frame["Sections"]) == ["S1", "S1"]
