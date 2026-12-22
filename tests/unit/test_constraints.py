from datetime import date, datetime, time, timezone

import pytest

from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.constraints.room_constraints import availability_covers
from scheduler.constraints.temporal_constraints import (
    find_candidate_temporal_violations,
)
from scheduler.domain.models import (
    DateTimeInterval,
    Section,
    TimePeriod,
    Timeslot,
)
from scheduler.domain.policies import (
    AllowAllRoomSharingPolicy,
    AllowedPairsRoomSharingPolicy,
    DenyAllRoomSharingPolicy,
)
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.preparation import build_scheduling_problem
from tests.helpers import basic_problem, exam, make_dataset, room, student


def test_availability_union_covers_complete_exam_interval():
    available = [
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 9, 0),
            end_at=datetime(2027, 1, 10, 10, 0),
        ),
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 10, 0),
            end_at=datetime(2027, 1, 10, 12, 0),
        ),
    ]
    room_model = room("R1", 10, available)
    interval = DateTimeInterval(
        start_at=datetime(2027, 1, 10, 9, 0),
        end_at=datetime(2027, 1, 10, 10, 30),
    )
    assert availability_covers(room_model, interval)
    assert not availability_covers(
        room("R2", 10, available[1:]),
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 9, 30),
            end_at=datetime(2027, 1, 10, 10, 30),
        ),
    )
    assert availability_covers(room("R3", 10, None), interval)
    assert not availability_covers(room("R4", 10, []), interval)


def test_availability_covers_rejects_mixed_timezone_awareness():
    available = [
        DateTimeInterval(
            start_at=datetime(2027, 1, 10, 9, 0, tzinfo=timezone.utc),
            end_at=datetime(2027, 1, 10, 12, 0, tzinfo=timezone.utc),
        )
    ]
    interval = DateTimeInterval(
        start_at=datetime(2027, 1, 10, 9, 0),
        end_at=datetime(2027, 1, 10, 10, 30),
    )
    with pytest.raises(ValueError, match="timezone awareness"):
        availability_covers(room("R1", 10, available), interval)


def test_temporal_overlap_and_120_minute_break():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10)],
        students=[
            student("ST1", ["EX1", "EX2"]),
            student("ST2", ["EX1"]),
            student("ST3", ["EX2"]),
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
                start_time=time(12, 0),
                end_time=time(15, 0),
            ),
        ],
    )
    problem = build_scheduling_problem(dataset)
    violations = find_candidate_temporal_violations(
        problem,
        "EX2",
        "TS1",
        {"EX1": "TS1"},
    )
    assert [violation.code for violation in violations] == ["H3"]
    violations = find_candidate_temporal_violations(
        problem,
        "EX2",
        "TS2",
        {"EX1": "TS1"},
    )
    assert [violation.code for violation in violations] == ["H4"]
    violations = find_candidate_temporal_violations(
        problem,
        "EX2",
        "TS3",
        {"EX1": "TS1"},
    )
    assert violations == ()
    assert len(dataset.students) == 3


def test_capacity_is_shared_and_floor_based():
    shared_students = [
        student("S1", ["EX1"], "SEC1"),
        student("S2", ["EX1"], "SEC1"),
        student("S3", ["EX2"], "SEC2"),
    ]
    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 4)],
        students=shared_students,
        sections=sections,
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    checker = FeasibilityChecker(problem, AllowAllRoomSharingPolicy())
    violations = checker.check_schedule(
        {"EX1": "TS1", "EX2": "TS1"},
        {
            "EX1": (
                RoomAllocation(
                    room_id="R1",
                    student_ids=("S1", "S2"),
                ),
            ),
            "EX2": (
                RoomAllocation(
                    room_id="R1",
                    student_ids=("S3",),
                ),
            ),
        },
    )
    assert "H6" in {violation.code for violation in violations}


def test_shared_room_policy_unconfigured_and_denied_are_explicit():
    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 20)],
        students=[student("S1", ["EX1"], "SEC1"), student("S2", ["EX2"], "SEC2")],
        sections=sections,
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    assignments = {"EX1": "TS1", "EX2": "TS1"}
    allocations = {
        "EX1": (RoomAllocation(room_id="R1", student_ids=("S1",)),),
        "EX2": (RoomAllocation(room_id="R1", student_ids=("S2",)),),
    }
    unconfigured = FeasibilityChecker(problem).check_schedule(
        assignments, allocations
    )
    sharing = [v for v in unconfigured if v.code == "H7"]
    assert len(sharing) == 1
    assert sharing[0].unverified
    denied = FeasibilityChecker(problem, DenyAllRoomSharingPolicy()).check_schedule(
        assignments, allocations
    )
    denied_sharing = [v for v in denied if v.code == "H7"]
    assert len(denied_sharing) == 1
    assert not denied_sharing[0].unverified
    allowed = FeasibilityChecker(problem, AllowAllRoomSharingPolicy()).check_schedule(
        assignments, allocations
    )
    assert "H7" not in {v.code for v in allowed}


def test_allowed_pairs_policy_checks_only_overlapping_pairs():
    from scheduler.domain.policies import AllocationInterval

    intervals = [
        AllocationInterval(
            "EX1",
            "R1",
            frozenset({"S1"}),
            datetime(2027, 1, 10, 9, 0),
            datetime(2027, 1, 10, 10, 0),
        ),
        AllocationInterval(
            "EX2",
            "R1",
            frozenset({"S2"}),
            datetime(2027, 1, 10, 9, 30),
            datetime(2027, 1, 10, 10, 30),
        ),
        AllocationInterval(
            "EX3",
            "R1",
            frozenset({"S3"}),
            datetime(2027, 1, 10, 10, 0),
            datetime(2027, 1, 10, 11, 0),
        ),
    ]
    policy = AllowedPairsRoomSharingPolicy(
        frozenset({("EX1", "EX2"), ("EX2", "EX3")})
    )
    result = policy.evaluate("R1", intervals)
    assert result.allowed
    denied_policy = AllowedPairsRoomSharingPolicy(
        frozenset({("EX1", "EX2")})
    )
    assert not denied_policy.evaluate("R1", intervals).allowed


def test_validator_detects_representative_violations():
    from scheduler.validation import validate_timetable

    problem = basic_problem()
    valid = Timetable(
        status="SCHEDULED",
        assignments={"EX1": "TS1", "EX2": "TS3"},
        allocations={
            "EX1": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),),
            "EX2": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),),
        },
    )
    assert validate_timetable(problem, valid).feasible

    missing = valid.model_copy(
        update={
            "assignments": {"EX1": "TS1"},
            "allocations": {"EX1": valid.allocations["EX1"]},
        }
    )
    codes = {v.code for v in validate_timetable(problem, missing).violations}
    assert {"H1", "H12"}.issubset(codes)

    overlap = valid.model_copy(
        update={"assignments": {"EX1": "TS1", "EX2": "TS1"}}
    )
    assert "H3" in {v.code for v in validate_timetable(problem, overlap).violations}

    short_break_problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1"), exam("EX2")],
            rooms=[room("R1", 10)],
            students=[
                student("ST1", ["EX1", "EX2"]),
                student("ST2", ["EX1"]),
                student("ST3", ["EX2"]),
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
                    start_time=time(12, 0),
                    end_time=time(15, 0),
                ),
            ],
        )
    )
    short_break = valid.model_copy(
        update={"assignments": {"EX1": "TS1", "EX2": "TS2"}}
    )
    assert "H4" in {
        v.code
        for v in validate_timetable(short_break_problem, short_break).violations
    }

    missing_student = valid.model_copy(
        update={
            "allocations": {
                "EX1": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),),
                "EX2": (RoomAllocation(room_id="R1", student_ids=("ST3",)),),
            }
        }
    )
    codes = {
        v.code for v in validate_timetable(problem, missing_student).violations
    }
    assert "H5" in codes

    duplicated_student = valid.model_copy(
        update={
            "allocations": {
                "EX1": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),),
                "EX2": (
                    RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),
                    RoomAllocation(room_id="R1", student_ids=("ST1",)),
                ),
            }
        }
    )
    codes = {
        v.code for v in validate_timetable(problem, duplicated_student).violations
    }
    assert "H11" in codes

    invalid_eligibility_dataset = make_dataset(
        examinations=[exam("EX1", eligible_timeslot_ids=["TS2"])],
        rooms=[room("R1", 10)],
        students=[student("ST1", ["EX1"])],
    )
    eligibility_problem = build_scheduling_problem(invalid_eligibility_dataset)
    invalid_eligibility = Timetable(
        assignments={"EX1": "TS1"},
        allocations={"EX1": (RoomAllocation(room_id="R1", student_ids=("ST1",)),)},
    )
    assert "H10" in {
        v.code
        for v in validate_timetable(eligibility_problem, invalid_eligibility).violations
    }


def test_validator_reports_unverified_policy_as_not_feasible():
    from scheduler.validation import validate_timetable

    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 20)],
        students=[student("S1", ["EX1"], "SEC1"), student("S2", ["EX2"], "SEC2")],
        sections=sections,
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1")
        ],
    )
    problem = build_scheduling_problem(dataset)
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS1"},
        allocations={
            "EX1": (RoomAllocation(room_id="R1", student_ids=("S1",)),),
            "EX2": (RoomAllocation(room_id="R1", student_ids=("S2",)),),
        },
    )
    report = validate_timetable(problem, timetable)
    assert not report.feasible
    assert report.policy_status == "UNVERIFIED"
    assert report.has_unverified_policy
