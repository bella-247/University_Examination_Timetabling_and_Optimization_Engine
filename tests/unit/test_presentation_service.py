from datetime import date, time

import pytest

from scheduler.algorithms import run_dsatur
from scheduler.domain.enums import SchedulingStatus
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
from scheduler.optimization.simulated_annealing import OptimizationHistoryEntry
from scheduler.preparation import build_scheduling_problem
from scheduler.services.presentation_service import (
    build_cohort_membership_views,
    build_dataset_capacity_precheck,
    build_exam_section_map,
    build_peak_demand_summary,
    build_room_occupancy_timeline,
    build_section_membership_views,
    build_student_load_summary,
    build_time_period_status_views,
    build_timetable_calendar_view,
    build_timetable_groupings,
)
from scheduler.ui.formatting import (
    cohort_membership_dataframe,
    optimization_history_dataframe,
    peak_demand_caption,
    policy_status_style,
    room_occupancy_dataframe,
    scheduling_status_style,
    section_membership_dataframe,
    student_load_caption,
    time_period_status_dataframe,
    timetable_dataframe,
)
from tests.helpers import (
    basic_problem,
    exam,
    make_dataset,
    room,
    student,
)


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
    cohort_frame = cohort_membership_dataframe(problem.dataset)
    section_frame = section_membership_dataframe(problem.dataset)
    assert not cohort_frame.empty
    assert not section_frame.empty
    assert "Student IDs" not in cohort_frame.columns
    assert "Student IDs" not in section_frame.columns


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
        "Immutable (referenced)",
        "Immutable (referenced)",
    ]
    assert list(frame["Start"]) == ["09:00", "13:00"]
    assert list(frame["Earliest resolved start"]) == [
        "2027-01-10 09:00",
        "2027-01-10 13:00",
    ]
    assert list(frame["Latest resolved end"]) == [
        "2027-01-10 12:00",
        "2027-01-10 16:00",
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
    assert list(frame["Start"]) == ["09:00", "09:00"]
    assert list(frame["End"]) == ["11:00", "11:00"]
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


def test_calendar_view_contains_all_configured_dates_periods_and_events():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX4")],
        rooms=[room("R1", 20)],
        students=[
            student("ST1", ["EX1"]),
            student("ST2", ["EX1"]),
        ],
        periods=[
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
            TimePeriod(
                id="P3",
                name="Evening",
                start_time=time(17, 0),
                end_time=time(19, 0),
            ),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            Timeslot(id="TS3", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset)
    timetable = Timetable(
        assignments={"EX1": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),
            )
        },
    )
    view = build_timetable_calendar_view(problem, timetable)

    assert view.dates == (date(2027, 1, 10), date(2027, 1, 11))
    assert [period.period_id for period in view.periods] == ["P1", "P2", "P3"]
    assert [option.value for option in view.department_options] == ["D1"]
    assert view.department_options[0].label == "D1 · Department 1"
    assert view.academic_years == (1,)
    assert [option.label for option in view.section_options] == ["S1 · Section 1"]
    assert [option.label for option in view.room_options] == ["R1 · Room R1"]

    assert len(view.events) == 1
    event = view.events[0]
    assert event.examination_id == "EX1"
    assert event.department_name == "Department 1"
    assert event.cohort_label == "D1 / Year 1"
    assert event.section_ids == ("S1",)
    assert event.student_count == 2
    assert event.scheduled
    assert not event.zero_enrollment
    assert event.date == date(2027, 1, 10)
    assert event.period_id == "P1"
    assert event.period_name == "Morning"
    assert event.start_at.isoformat() == "2027-01-10T09:00:00"
    assert event.end_at.isoformat() == "2027-01-10T11:00:00"
    assert event.duration_minutes == 120
    assert event.rooms[0].room_name == "Room R1"
    assert event.rooms[0].student_count == 2

    assert len(view.unscheduled) == 1
    unscheduled = view.unscheduled[0]
    assert unscheduled.examination_id == "EX4"
    assert not unscheduled.scheduled
    assert unscheduled.zero_enrollment
    assert unscheduled.student_count == 0
    assert unscheduled.start_at is None
    assert view.room_entries[0].examination_id == "EX1"


def test_calendar_period_rows_preserve_overlapping_windows():
    dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 20)],
        students=[student("ST1", ["EX1"])],
        periods=[
            TimePeriod(
                id="P1",
                name="Morning",
                start_time=time(9, 0),
                end_time=time(12, 0),
            ),
            TimePeriod(
                id="P2",
                name="Late Morning",
                start_time=time(11, 0),
                end_time=time(13, 0),
            ),
            TimePeriod(
                id="P3",
                name="Afternoon",
                start_time=time(14, 0),
                end_time=time(16, 0),
            ),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 11), period_id="P2"),
        ],
    )
    problem = build_scheduling_problem(dataset)
    view = build_timetable_calendar_view(problem, Timetable())
    rows = {period.period_id: period for period in view.periods}

    assert list(rows) == ["P1", "P2", "P3"]
    assert rows["P1"].start_time == "09:00"
    assert rows["P1"].end_time == "12:00"
    assert rows["P1"].overlapping_period_ids == ("P2",)
    assert rows["P2"].overlapping_period_ids == ("P1",)
    assert rows["P3"].overlapping_period_ids == ()


def test_room_occupancy_peak_is_scoped_to_room_and_date():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10)],
        students=[
            student(f"ST{index}", ["EX1"])
            for index in range(1, 8)
        ]
        + [
            student("ST8", ["EX2"]),
            student("ST9", ["EX2"]),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS3"},
        allocations={
            "EX1": (
                RoomAllocation(
                    room_id="R1",
                    student_ids=tuple(f"ST{index}" for index in range(1, 8)),
                ),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST8", "ST9")),
            ),
        },
    )
    timeline = build_room_occupancy_timeline(problem, timetable)
    by_exam = {entry.examination_id: entry for entry in timeline}

    assert by_exam["EX1"].date == date(2027, 1, 10)
    assert by_exam["EX1"].room_peak_students == 7
    assert by_exam["EX1"].usable_capacity == 5
    assert not by_exam["EX1"].within_usable_capacity
    assert by_exam["EX2"].date == date(2027, 1, 11)
    assert by_exam["EX2"].room_peak_students == 2
    assert by_exam["EX2"].usable_capacity == 5
    assert by_exam["EX2"].within_usable_capacity


def test_dataset_capacity_precheck_aggregates_seat_slots_and_splitting():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10), room("R2", 5)],
        students=[
            student(f"ST{index}", ["EX1"])
            for index in range(1, 7)
        ]
        + [student("ST7", ["EX2"]), student("ST8", ["EX2"])],
    )

    precheck = build_dataset_capacity_precheck(dataset, capacity_factor=0.5)

    assert precheck.usable_seat_slots == (5 + 2) * 4
    assert precheck.student_exam_sittings == 8
    assert precheck.seat_slot_headroom == 20
    assert precheck.aggregate_capacity_sufficient
    assert precheck.largest_exam_enrollment == 6
    assert precheck.largest_room_usable_capacity == 5
    assert precheck.requires_room_splitting

    limited = dataset.model_copy(update={"timeslots": dataset.timeslots[:1]})
    limited_precheck = build_dataset_capacity_precheck(
        limited,
        capacity_factor=0.5,
    )
    assert limited_precheck.usable_seat_slots == 7
    assert not limited_precheck.aggregate_capacity_sufficient


def test_peak_demand_summary_finds_busiest_date_period_and_utilization():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2"), exam("EX3")],
        rooms=[room("R1", 20), room("R2", 10)],
        students=[
            student("ST1", ["EX1"]),
            student("ST2", ["EX1"]),
            student("ST3", ["EX2"]),
            student("ST4", ["EX2"]),
            student("ST5", ["EX2"]),
            student("ST6", ["EX2"]),
            student("ST7", ["EX3"]),
            student("ST8", ["EX3"]),
            student("ST9", ["EX3"]),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            Timeslot(id="TS3", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS2", "EX3": "TS3"},
    )

    peak = build_peak_demand_summary(problem, timetable)
    assert peak is not None
    assert peak.date == date(2027, 1, 10)
    assert peak.period_id == "P2"
    assert peak.period_name == "Afternoon"
    assert peak.student_count == 4
    assert peak.usable_capacity == 15
    assert peak.utilization_ratio == pytest.approx(4 / 15)
    assert (
        build_timetable_calendar_view(problem, timetable).peak_demand == peak
    )
    assert peak_demand_caption(peak) == (
        "Peak: **Sun 10 Jan** · **Afternoon** · "
        "4 / 15 usable seats (27%)"
    )
    assert build_peak_demand_summary(problem, Timetable()) is None


def test_student_load_summary_counts_active_days_max_and_consecutive_pairs():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2"), exam("EX3")],
        rooms=[room("R1", 20)],
        students=[
            student("ST1", ["EX1", "EX2"]),
            student("ST2", ["EX1", "EX3"]),
            student("ST3", ["EX2"]),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            Timeslot(id="TS3", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS2", "EX3": "TS3"},
    )

    load = build_student_load_summary(problem, timetable)

    assert load.students_with_scheduled_exams == 3
    assert load.average_exams_per_active_day == pytest.approx(5 / 4)
    assert load.max_exams_per_student_per_day == 2
    assert load.back_to_back_pairs == 1
    assert student_load_caption(load) == (
        "Student load: **1.25** avg exams per active student-day · "
        "**2** max exams for one student in a day · "
        "**1** same-day consecutive pair(s)"
    )
    empty_load = build_student_load_summary(problem, Timetable())
    assert empty_load.average_exams_per_active_day == 0.0
    assert empty_load.max_exams_per_student_per_day == 0
    assert empty_load.back_to_back_pairs == 0


@pytest.mark.parametrize(
    ("status", "label", "tone"),
    [
        (SchedulingStatus.SCHEDULED, "Scheduled", "green"),
        (SchedulingStatus.INFEASIBLE, "Infeasible", "red"),
        (SchedulingStatus.HEURISTIC_FAILURE, "Heuristic failure", "red"),
        (SchedulingStatus.SEARCH_LIMIT_REACHED, "Search limit reached", "orange"),
        (SchedulingStatus.POLICY_UNVERIFIED, "Policy unverified", "orange"),
        (SchedulingStatus.INVALID_INPUT, "Invalid input", "red"),
        (SchedulingStatus.ERROR, "Error", "red"),
        ("FUTURE_STATUS", "Future Status", "gray"),
    ],
)
def test_scheduling_status_style_maps_every_status(status, label, tone):
    style = scheduling_status_style(status)
    assert style.label == label
    assert style.tone == tone


@pytest.mark.parametrize(
    ("status", "label", "tone"),
    [
        ("ALLOWED", "Allowed", "green"),
        ("VERIFIED", "Verified", "green"),
        ("UNVERIFIED", "Unverified", "orange"),
        ("UNVERIFIABLE", "Unverifiable", "orange"),
        ("DENIED", "Denied", "red"),
        ("NOT_REQUIRED", "No room sharing", "gray"),
        ("FUTURE", "Future", "gray"),
    ],
)
def test_policy_status_style_maps_every_status(status, label, tone):
    style = policy_status_style(status)
    assert style.label == label
    assert style.tone == tone


def test_optimization_history_dataframe_handles_missing_and_present_history():
    empty = optimization_history_dataframe(None)
    assert empty.empty
    assert list(empty.columns) == [
        "Iteration",
        "Current Cost",
        "Best-so-far Cost",
        "Temperature",
        "Event",
        "Move Type",
        "Accepted Moves",
        "Rejected Infeasible",
    ]

    result = type(
        "Optimization",
        (),
        {
            "history": (
                OptimizationHistoryEntry(
                    iteration=1,
                    current_cost=10.0,
                    best_cost=9.5,
                    temperature=5.0,
                    accepted=True,
                    rejected_infeasible=False,
                    event="ACCEPTED",
                    move_type="SHIFT",
                    accepted_moves=1,
                    rejected_infeasible_candidates=2,
                ),
            )
        },
    )()
    frame = optimization_history_dataframe(result)
    assert list(frame["Iteration"]) == [1]
    assert list(frame["Current Cost"]) == [10.0]
    assert list(frame["Best-so-far Cost"]) == [9.5]
    assert list(frame["Event"]) == ["ACCEPTED"]
    assert list(frame["Move Type"]) == ["SHIFT"]
    assert list(frame["Accepted Moves"]) == [1]
    assert list(frame["Rejected Infeasible"]) == [2]
