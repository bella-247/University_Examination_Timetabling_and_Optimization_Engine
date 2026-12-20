from datetime import date

from scheduler.algorithms import DSaturScheduler, run_dsatur, solve_dsatur
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import Section, Timeslot
from scheduler.domain.policies import AllowAllRoomSharingPolicy
from scheduler.preparation import build_scheduling_problem
from scheduler.validation import validate_timetable
from tests.helpers import basic_problem, exam, make_dataset, room, student


def test_dsatur_schedules_and_validates_basic_problem():
    problem = basic_problem()
    result = run_dsatur(problem)
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.timetable.assignments == {"EX1": "TS1", "EX2": "TS2"}
    assert result.unscheduled_exam_ids == ()
    assert result.reason_code == ""
    assert result.statistics is not None
    assert result.statistics.algorithm == "DSATUR"
    assert result.statistics.search_nodes >= 2
    assert validate_timetable(problem, result.timetable).feasible


def test_dsatur_backtracks_when_first_candidate_dead_ends():
    dataset = make_dataset(
        examinations=[
            exam("A", eligible_timeslot_ids=["TS1", "TS2"]),
            exam("B", eligible_timeslot_ids=["TS1"]),
            exam("C", eligible_timeslot_ids=["TS1"]),
        ],
        rooms=[room("R1", 20)],
        students=[
            student("ST1", ["A", "B"]),
            student("ST2", ["A", "C"]),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    result = DSaturScheduler(
        problem,
        sharing_policy=AllowAllRoomSharingPolicy(),
    ).solve()
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.statistics is not None
    assert result.statistics.search_nodes >= 1
    assert result.statistics.backtracks >= 1
    assert result.timetable.assignments["A"] == "TS2"
    assert result.timetable.assignments["B"] == "TS1"
    assert result.timetable.assignments["C"] == "TS1"
    assert validate_timetable(
        problem,
        result.timetable,
        sharing_policy=AllowAllRoomSharingPolicy(),
    ).feasible


def test_dsatur_search_limit_is_reported_distinctly():
    problem = basic_problem()
    result = DSaturScheduler(problem, max_search_nodes=1).solve()
    assert result.status is SchedulingStatus.SEARCH_LIMIT_REACHED
    assert result.reason_code == "SEARCH_LIMIT_REACHED"
    assert result.statistics is not None
    assert result.statistics.search_nodes == 1
    assert result.statistics.backtracks == 0
    assert result.timetable.assignments == {}
    assert result.unscheduled_exam_ids == ("EX1", "EX2")


def test_dsatur_proves_infeasibility_only_when_search_is_exhaustive():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1", duration_minutes=300)],
            rooms=[room("R1", 10)],
            students=[student("ST1", ["EX1"])],
        )
    )
    result = solve_dsatur(problem)
    assert result.status is SchedulingStatus.INFEASIBLE
    assert result.reason_code == "INFEASIBLE"
    assert "exhausted its complete defined candidate search space" in result.reason
    assert result.timetable.assignments == {}
    assert result.unscheduled_exam_ids == ("EX1",)


def test_dsatur_missing_policy_never_claims_infeasibility():
    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1"), exam("EX2")],
            rooms=[room("R1", 20)],
            students=[
                student("S1", ["EX1"], "SEC1"),
                student("S2", ["EX2"], "SEC2"),
            ],
            sections=sections,
            timeslots=[
                Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1")
            ],
        )
    )
    result = run_dsatur(problem)
    assert result.status is SchedulingStatus.POLICY_UNVERIFIED
    assert result.reason_code == "POLICY_UNVERIFIED"


def test_dsatur_rejects_negative_min_break():
    import pytest

    problem = basic_problem()
    with pytest.raises(ValueError, match="min_break_minutes"):
        DSaturScheduler(problem, min_break_minutes=-1)


def test_dsatur_handles_empty_examinations():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[],
            rooms=[room("R1", 10)],
            students=[],
        )
    )
    result = run_dsatur(problem)
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.timetable.assignments == {}


def test_schedule_state_apply_and_undo_restores_exact_state():
    from scheduler.scheduling.schedule_state import ScheduleState
    from scheduler.domain.timetable import RoomAllocation

    problem = basic_problem()
    state = ScheduleState(problem)
    before_assignments = dict(state.assignments)
    before_allocations = dict(state.allocations)

    allocs = (RoomAllocation(room_id="R1", student_ids=("ST1",)),)
    state.apply_assignment("EX1", "TS1", allocs)
    assert "EX1" in state.assignments
    assert "EX1" in state.allocations

    state.undo_assignment("EX1")
    assert state.assignments == before_assignments
    assert state.allocations == before_allocations
