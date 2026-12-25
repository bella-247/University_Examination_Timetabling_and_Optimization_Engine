from scheduler.algorithms import run_dsatur
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.timetable import Timetable
from scheduler.infrastructure.configuration import EngineConfiguration
from scheduler.optimization.objective import evaluate_objective
from scheduler.optimization.simulated_annealing import (
    OptimizationStatistics,
    SimulatedAnnealingResult,
)
from scheduler.services.scheduling_service import SchedulingService
from tests.helpers import basic_problem


def _make_sa_result(
    problem,
    timetable: Timetable,
    *,
    status: SchedulingStatus = SchedulingStatus.SCHEDULED,
    reason: str = "",
    reason_code: str = "",
) -> SimulatedAnnealingResult:
    objective = evaluate_objective(
        problem,
        timetable.assignments,
        timetable.allocations,
    )
    return SimulatedAnnealingResult(
        status=status,
        timetable=timetable,
        initial_timetable=timetable,
        current_timetable=timetable,
        initial_objective=objective,
        best_objective=objective,
        current_objective=objective,
        history=(),
        statistics=OptimizationStatistics(
            iterations=1,
            elapsed_seconds=0.01,
            allocation_calls=0,
        ),
        reason=reason,
        reason_code=reason_code,
    )


def test_sa_success_valid_uses_sa_timetable(monkeypatch):
    problem = basic_problem()
    construction = run_dsatur(problem)
    config = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
    )
    service = SchedulingService(problem, config)
    monkeypatch.setattr(
        service,
        "optimize",
        lambda *args, **kwargs: _make_sa_result(
            problem,
            construction.timetable,
            status=SchedulingStatus.SCHEDULED,
        ),
    )

    result = service.run()

    assert result.status is SchedulingStatus.SCHEDULED
    assert result.feasible
    assert result.reason_code == ""
    assert result.timetable == construction.timetable


def test_sa_failure_preserves_valid_construction_timetable(monkeypatch):
    problem = basic_problem()
    construction = run_dsatur(problem)
    config = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
    )
    service = SchedulingService(problem, config)
    monkeypatch.setattr(
        service,
        "optimize",
        lambda *args, **kwargs: _make_sa_result(
            problem,
            construction.timetable,
            status=SchedulingStatus.ERROR,
            reason="SA stopped early",
            reason_code="SA_ERROR",
        ),
    )

    result = service.run()

    assert result.status is SchedulingStatus.SCHEDULED
    assert result.feasible
    assert result.timetable == construction.timetable
    assert result.reason_code == "OPTIMIZATION_FAILED_TIMETABLE_PRESERVED"
    assert "SA stopped early" in result.reason


def test_sa_invalid_timetable_preserves_valid_construction_timetable(
    monkeypatch,
):
    problem = basic_problem()
    construction = run_dsatur(problem)
    invalid_timetable = construction.timetable.model_copy(
        update={
            "assignments": {"EX1": "TS1"},
            "allocations": {"EX1": construction.timetable.allocations["EX1"]},
        }
    )
    config = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
    )
    service = SchedulingService(problem, config)
    monkeypatch.setattr(
        service,
        "optimize",
        lambda *args, **kwargs: _make_sa_result(
            problem,
            invalid_timetable,
            status=SchedulingStatus.SCHEDULED,
        ),
    )

    result = service.run()

    assert result.status is SchedulingStatus.SCHEDULED
    assert result.feasible
    assert result.timetable == construction.timetable
    assert result.reason_code == "OPTIMIZATION_INVALID_TIMETABLE_PRESERVED"
    assert "failed independent validation" in result.reason


def test_sa_exception_preserves_valid_construction_timetable(monkeypatch):
    problem = basic_problem()
    construction = run_dsatur(problem)
    config = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
    )
    service = SchedulingService(problem, config)

    def _boom(*args, **kwargs):
        raise RuntimeError("unexpected SA crash")

    monkeypatch.setattr(service, "optimize", _boom)

    result = service.run()

    assert result.status is SchedulingStatus.SCHEDULED
    assert result.feasible
    assert result.timetable == construction.timetable
    assert result.optimization_result is None
    assert result.reason_code == "OPTIMIZATION_EXCEPTION_TIMETABLE_PRESERVED"
    assert "unexpected SA crash" in result.reason


def test_construction_failure_does_not_invoke_sa(monkeypatch):
    problem = basic_problem()
    config = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
        min_break_minutes=10_000,
    )
    service = SchedulingService(problem, config)
    called = False

    def _should_not_run(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("SA must not run when construction fails.")

    monkeypatch.setattr(service, "optimize", _should_not_run)

    result = service.run()

    assert result.status is not SchedulingStatus.SCHEDULED
    assert not called
