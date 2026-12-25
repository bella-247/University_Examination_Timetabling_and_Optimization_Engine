from datetime import date

import pytest

from scheduler.algorithms.dsatur import DSaturScheduler
from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import Section, Timeslot
from scheduler.domain.policies import DenyAllRoomSharingPolicy
from scheduler.preparation.problem_builder import build_scheduling_problem
from scheduler.validation.schedule_validator import validate_timetable
from tests.helpers import exam, make_dataset, room, student


def _multi_room_problem():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[
            room("R1", 10),  # usable 5
            room("R2", 6),   # usable 3
            room("R3", 6),   # usable 3
        ],
        students=[
            student("S1", ["EX1"], "SEC1"),
            student("S2", ["EX1"], "SEC1"),
            student("S3", ["EX1"], "SEC1"),
            student("S4", ["EX1"], "SEC1"),
            student("S5", ["EX2"], "SEC2"),
            student("S6", ["EX2"], "SEC2"),
            student("S7", ["EX2"], "SEC2"),
            student("S8", ["EX2"], "SEC2"),
        ],
        sections=[
            Section(id="SEC1", name="A", department_id="D1", academic_year=1),
            Section(id="SEC2", name="B", department_id="D1", academic_year=1),
        ],
        timeslots=[Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1")],
    )
    return build_scheduling_problem(dataset, capacity_factor=0.5)


def test_allocate_exam_alternatives_returns_multiple_room_combos():
    problem = _multi_room_problem()
    allocator = RoomAllocator(
        problem,
        sharing_policy=DenyAllRoomSharingPolicy(),
    )
    alternatives, truncated, policy_unverified, _ = (
        allocator.allocate_exam_alternatives(
            "EX1",
            "TS1",
            {},
            {},
            max_alternatives=8,
        )
    )
    combos = {tuple(item.room_id for item in allocs) for allocs in alternatives}
    assert not truncated
    assert not policy_unverified
    assert ("R1",) in combos
    assert ("R2", "R3") in combos


def test_allocate_exam_alternatives_reports_truncation():
    problem = _multi_room_problem()
    allocator = RoomAllocator(
        problem,
        sharing_policy=DenyAllRoomSharingPolicy(),
    )
    alternatives, truncated, _, _ = allocator.allocate_exam_alternatives(
        "EX1",
        "TS1",
        {},
        {},
        max_alternatives=1,
    )
    assert len(alternatives) == 1
    assert truncated is True


def test_dsatur_rejects_non_positive_max_room_alternatives():
    problem = _multi_room_problem()
    with pytest.raises(ValueError, match="max_room_alternatives"):
        DSaturScheduler(problem, max_room_alternatives=0)


def test_dsatur_schedules_competing_exams_with_alternative_rooms():
    problem = _multi_room_problem()
    result = DSaturScheduler(
        problem,
        sharing_policy=DenyAllRoomSharingPolicy(),
        max_room_alternatives=8,
    ).solve()
    assert result.status is SchedulingStatus.SCHEDULED
    assert validate_timetable(
        problem,
        result.timetable,
        sharing_policy=DenyAllRoomSharingPolicy(),
    ).feasible


def test_dsatur_is_deterministic_with_room_alternatives():
    problem = _multi_room_problem()
    first = DSaturScheduler(
        problem,
        sharing_policy=DenyAllRoomSharingPolicy(),
        max_room_alternatives=8,
    ).solve()
    second = DSaturScheduler(
        problem,
        sharing_policy=DenyAllRoomSharingPolicy(),
        max_room_alternatives=8,
    ).solve()
    assert first.status == second.status
    assert first.timetable == second.timetable
    assert first.statistics.search_nodes == second.statistics.search_nodes
    assert first.statistics.backtracks == second.statistics.backtracks
