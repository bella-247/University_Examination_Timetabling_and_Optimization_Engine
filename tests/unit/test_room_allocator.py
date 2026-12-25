from datetime import date

from scheduler.allocation import (
    AllocationStatus,
    RoomAllocator,
    allocate_exam_rooms,
)
from scheduler.domain.policies import (
    AllowAllRoomSharingPolicy,
    DenyAllRoomSharingPolicy,
)
from scheduler.domain.models import Section, Timeslot
from scheduler.domain.timetable import RoomAllocation
from scheduler.preparation import build_scheduling_problem
from tests.helpers import exam, make_dataset, room, student


def students_for(prefix: str, count: int, exam_id: str = "EX1"):
    return [
        student(f"{prefix}{index}", [exam_id])
        for index in range(1, count + 1)
    ]


def test_allocator_splits_exam_across_rooms_and_covers_students_once():
    dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 4), room("R2", 4)],
        students=students_for("EN", 4),
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    result = RoomAllocator(problem).allocate_exam(
        "EX1",
        "TS1",
        assignments={},
        allocations={},
    )
    assert result.ok
    assert [allocation.room_id for allocation in result.allocations] == ["R1", "R2"]
    allocated_ids = [
        student_id
        for allocation in result.allocations
        for student_id in allocation.student_ids
    ]
    assert sorted(allocated_ids) == ["EN1", "EN2", "EN3", "EN4"]
    assert all(allocation.student_count == 2 for allocation in result.allocations)


def test_allocator_respects_strategy_and_usable_capacity():
    best_fit_dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 20), room("R2", 10)],
        students=students_for("EN", 4),
    )
    best_fit_problem = build_scheduling_problem(
        best_fit_dataset, capacity_factor=0.5
    )
    best_fit = RoomAllocator(best_fit_problem).allocate_exam(
        "EX1", "TS1", {}, {}
    )
    assert [allocation.room_id for allocation in best_fit.allocations] == ["R2"]

    spread_dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 20), room("R2", 10)],
        students=students_for("EN", 7),
    )
    spread_problem = build_scheduling_problem(
        spread_dataset, capacity_factor=0.5
    )
    spread = RoomAllocator(spread_problem).allocate_exam(
        "EX1", "TS1", {}, {}, strategy="SPREAD"
    )
    assert spread.ok
    assert [allocation.room_id for allocation in spread.allocations] == ["R1", "R2"]
    by_room = {
        allocation.room_id: allocation.student_count
        for allocation in spread.allocations
    }
    assert by_room == {"R1": 2, "R2": 5}


def test_allocator_excludes_rooms_and_handles_zero_enrollment():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10), room("R2", 10)],
        students=students_for("EN", 2),
        sections=[
            Section(id="S1", name="Section", department_id="D1", academic_year=1)
        ],
    )
    problem = build_scheduling_problem(dataset)
    result = allocate_exam_rooms(
        problem,
        "EX1",
        "TS1",
        {},
        {},
        excluded_room_ids=frozenset({"R1"}),
    )
    assert result.ok
    assert [allocation.room_id for allocation in result.allocations] == ["R2"]

    no_students_dataset = make_dataset(
        examinations=[exam("EX2")],
        rooms=[room("R1", 10)],
        students=[],
        sections=[
            Section(id="S1", name="Section", department_id="D1", academic_year=1)
        ],
    )
    empty_problem = build_scheduling_problem(no_students_dataset)
    empty = allocate_exam_rooms(empty_problem, "EX2", "TS1", {}, {})
    assert empty.status is AllocationStatus.ALLOCATED
    assert empty.allocations == ()
    assert empty.ok


def shared_room_problem():
    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 20)],
        students=[
            student("S1", ["EX1"], "SEC1"),
            student("S2", ["EX1"], "SEC1"),
            student("S3", ["EX2"], "SEC2"),
            student("S4", ["EX2"], "SEC2"),
        ],
        sections=sections,
        timeslots=[Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1")],
    )
    return build_scheduling_problem(dataset, capacity_factor=0.5)


def test_unconfigured_and_denied_policies_block_overlapping_room_sharing():
    problem = shared_room_problem()
    allocator = RoomAllocator(problem)
    first = allocator.allocate_exam("EX1", "TS1", {}, {})
    assert first.ok
    second = allocator.allocate_exam(
        "EX2",
        "TS1",
        {"EX1": "TS1"},
        {"EX1": first.allocations},
    )
    assert second.status is AllocationStatus.POLICY_UNVERIFIED
    assert second.policy_unverified
    assert second.allocations == ()

    denied_allocator = RoomAllocator(problem, DenyAllRoomSharingPolicy())
    first = denied_allocator.allocate_exam("EX1", "TS1", {}, {})
    denied = denied_allocator.allocate_exam(
        "EX2",
        "TS1",
        {"EX1": "TS1"},
        {"EX1": first.allocations},
    )
    assert denied.status is AllocationStatus.NO_FEASIBLE_ALLOCATION
    assert not denied.policy_unverified


def test_allow_all_policy_permits_shared_overlap():
    problem = shared_room_problem()
    allocator = RoomAllocator(problem, AllowAllRoomSharingPolicy())
    first = allocator.allocate_exam("EX1", "TS1", {}, {})
    second = allocator.allocate_exam(
        "EX2",
        "TS1",
        {"EX1": "TS1"},
        {"EX1": first.allocations},
    )
    assert second.ok
    assert second.allocations[0].room_id == "R1"
    assert len(second.allocations[0].student_ids) == 2
    assert isinstance(first.allocations[0], RoomAllocation)


def test_room_allocator_respects_custom_min_break_minutes():
    from datetime import date, time
    from scheduler.domain.models import TimePeriod, Timeslot
    from scheduler.preparation.problem_builder import (
        build_scheduling_problem,
    )
    from tests.helpers import exam, make_dataset, room, student

    problem = build_scheduling_problem(
        make_dataset(
            examinations=[
                exam("EX1", duration_minutes=120),
                exam("EX2", duration_minutes=120),
            ],
            students=[student("S1", ["EX1", "EX2"])],
            rooms=[room("R1", 10)],
            periods=[
                TimePeriod(
                    id="P1",
                    name="Period 1",
                    start_time=time(9, 0),
                    end_time=time(11, 0),
                ),
                TimePeriod(
                    id="P2",
                    name="Period 2",
                    start_time=time(11, 30),
                    end_time=time(13, 30),
                ),
            ],
            timeslots=[
                Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
                Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            ],
        )
    )
    default_allocator = RoomAllocator(problem)
    first = default_allocator.allocate_exam("EX1", "TS1", {}, {})
    assert first.ok
    rejected = default_allocator.allocate_exam(
        "EX2", "TS2", {"EX1": "TS1"}, {"EX1": first.allocations}
    )
    assert rejected.status is AllocationStatus.NO_FEASIBLE_ALLOCATION

    custom_allocator = RoomAllocator(problem, min_break_minutes=30)
    accepted = custom_allocator.allocate_exam(
        "EX2", "TS2", {"EX1": "TS1"}, {"EX1": first.allocations}
    )
    assert accepted.ok
