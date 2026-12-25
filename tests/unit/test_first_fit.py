from datetime import date

from scheduler.algorithms import run_first_fit, solve_first_fit
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import Section, Timeslot
from scheduler.validation import validate_timetable
from tests.helpers import basic_problem, exam, make_dataset, room, student
from scheduler.preparation import build_scheduling_problem


def test_first_fit_schedules_deterministically():
    problem = basic_problem()
    first = run_first_fit(problem)
    second = solve_first_fit(problem)
    assert first.status is SchedulingStatus.SCHEDULED
    assert first.timetable.assignments == {"EX1": "TS1", "EX2": "TS2"}
    assert first.timetable.assignments == second.timetable.assignments
    assert first.timetable.allocations == second.timetable.allocations
    assert first.unscheduled_exam_ids == ()
    assert first.statistics is not None
    assert first.statistics.algorithm == "FIRST_FIT"
    assert first.statistics.backtracks == 0
    assert validate_timetable(problem, first.timetable).feasible


def test_first_fit_failure_is_greedy_limit_not_infeasibility():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1", duration_minutes=300)],
            rooms=[room("R1", 10)],
            students=[student("ST1", ["EX1"])],
        )
    )
    result = run_first_fit(problem)
    assert result.status is SchedulingStatus.SEARCH_LIMIT_REACHED
    assert result.reason_code == "GREEDY_FAILURE"
    assert "not proof of infeasibility" in result.reason
    assert result.timetable.assignments == {}
    assert result.unscheduled_exam_ids == ("EX1",)
    assert result.statistics is not None
    assert result.statistics.backtracks == 0


def test_first_fit_reports_policy_unverified_when_sharing_is_required():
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
    result = run_first_fit(problem)
    assert result.status is SchedulingStatus.SEARCH_LIMIT_REACHED
    assert result.reason_code == "POLICY_UNVERIFIED"


def test_first_fit_rejects_negative_min_break():
    import pytest
    from scheduler.algorithms.first_fit import FirstFitScheduler

    problem = basic_problem()
    with pytest.raises(ValueError, match="min_break_minutes"):
        FirstFitScheduler(problem, min_break_minutes=-1)


def test_first_fit_handles_empty_examinations():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[],
            rooms=[room("R1", 10)],
            students=[],
        )
    )
    result = run_first_fit(problem)
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.timetable.assignments == {}
