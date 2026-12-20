import json

import pytest

from scheduler.algorithms import run_dsatur
from scheduler.domain.enums import SchedulingStatus
from scheduler.evaluation import evaluate_schedule, compare_algorithms
from scheduler.infrastructure import (
    EngineConfiguration,
    RoomSharingPolicyConfiguration,
    RoomSharingPolicyMode,
)
from scheduler.optimization import (
    SimulatedAnnealingConfig,
    SimulatedAnnealingResult,
    evaluate_objective,
)
from scheduler.services import (
    EvaluationService,
    SchedulingService,
    run_repeated_sa_experiments,
    run_scheduling,
)
from scheduler.validation import validate_timetable
from tests.helpers import basic_problem


def small_sa_config(seed: int = 5) -> SimulatedAnnealingConfig:
    return SimulatedAnnealingConfig(
        initial_temperature=20.0,
        minimum_temperature=0.1,
        cooling_rate=0.7,
        iterations_per_temperature=2,
        max_iterations=6,
        seed=seed,
    )


def test_service_runs_first_fit_dsatur_and_sa_pipeline():
    problem = basic_problem()
    configuration = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
        sa_config=small_sa_config(),
    )
    service = SchedulingService(problem, configuration)
    first_fit = service.run(algorithm="FIRST_FIT", optimize=False)
    dsatur_run = service.run(algorithm="DSATUR", optimize=False)
    sa_run = service.run(algorithm="DSATUR+SA")

    for run in (first_fit, dsatur_run, sa_run):
        assert run.status is SchedulingStatus.SCHEDULED
        assert run.ok
        assert run.feasible
        assert run.validation_report.feasible
        assert run.evaluation.feasible
        assert run.evaluation.validation_passed
        assert run.evaluation.scheduled_examinations == 2
        assert run.evaluation.unscheduled_examinations == 0
        assert validate_timetable(problem, run.timetable).feasible
        assert run.configuration_metadata["sharing_policy_name"] == "unconfigured"
        assert run.configuration_metadata["sharing_policy_status"] == "NOT_REQUIRED"

    assert first_fit.algorithm == "FIRST_FIT"
    assert first_fit.optimization_result is None
    assert dsatur_run.algorithm == "DSATUR"
    assert dsatur_run.optimization_result is None
    assert sa_run.algorithm == "DSATUR+SA"
    assert sa_run.optimization_result is not None
    assert sa_run.optimization_result.ok
    assert sa_run.evaluation.iterations == 6
    assert sa_run.evaluation.initial_objective_total is not None
    assert sa_run.evaluation.final_objective_total is not None
    assert sa_run.evaluation.final_objective_total == sa_run.evaluation.objective_total

    direct = run_scheduling(problem, configuration, algorithm="FIRST_FIT", optimize=False)
    assert direct.status is SchedulingStatus.SCHEDULED
    assert direct.timetable == first_fit.timetable


def test_scheduling_service_preserves_construction_when_sa_fails(monkeypatch):
    problem = basic_problem()
    configuration = EngineConfiguration(
        algorithm="DSATUR",
        enable_simulated_annealing=True,
        sa_config=small_sa_config(),
    )
    service = SchedulingService(problem, configuration)
    construction = service.run(algorithm="DSATUR", optimize=False)
    objective = evaluate_objective(
        problem,
        construction.timetable.assignments,
        construction.timetable.allocations,
    )
    failed = SimulatedAnnealingResult(
        status=SchedulingStatus.INVALID_INPUT,
        initial_timetable=construction.timetable,
        timetable=construction.timetable,
        current_timetable=construction.timetable,
        initial_objective=objective,
        best_objective=objective,
        current_objective=objective,
        reason="Forced failure.",
        reason_code="INVALID_INPUT",
    )
    monkeypatch.setattr(service, "optimize", lambda *args, **kwargs: failed)
    result = service.run(algorithm="DSATUR", optimize=True)
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.timetable == construction.timetable
    assert result.reason_code == "OPTIMIZATION_FAILED_TIMETABLE_PRESERVED"
    assert "Forced failure." in result.reason
    assert result.optimization_result is failed
    assert result.evaluation.feasible


def test_evaluation_metrics_gaps_and_algorithm_comparison():
    problem = basic_problem()
    dsatur = run_dsatur(problem)
    metrics = evaluate_schedule(
        problem,
        dsatur.timetable,
        algorithm="DSATUR",
    )
    assert metrics.feasible
    assert metrics.objective_total == pytest.approx(1.6)
    assert metrics.scheduled_examinations == 2
    assert metrics.timeslots_used == 2
    assert metrics.rooms_used == 1
    assert metrics.student_gaps.consecutive_pairs == 1
    assert metrics.student_gaps.same_day_gap_count == 1
    assert metrics.student_gaps.same_day_gap_minutes == 120.0
    assert metrics.student_gaps.break_violation_count == 0
    assert metrics.student_gaps.overlap_pairs == 0
    assert metrics.improvement_percentage == 0.0
    assert metrics.as_dict()["algorithm"] == "DSATUR"

    zero_improvement = evaluate_schedule(
        problem,
        dsatur.timetable,
        algorithm="X",
        initial_objective_total=0.0,
        final_objective_total=0.0,
    )
    assert zero_improvement.improvement_percentage is None

    rows = compare_algorithms({"DSATUR": metrics})
    assert rows[0]["algorithm"] == "DSATUR"
    rows = EvaluationService.compare({"DSATUR": metrics})
    assert rows[0]["algorithm"] == "DSATUR"
    sequence_rows = compare_algorithms([metrics])
    assert sequence_rows[0]["algorithm"] == "DSATUR"


def test_repeated_sa_experiments_keep_runs_and_summarize_costs():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    result = run_repeated_sa_experiments(
        problem,
        initial,
        seeds=[1, 2, 3],
        base_config=small_sa_config(),
    )
    assert len(result.runs) == 3
    assert result.summary.total_runs == 3
    assert result.summary.scheduled_runs == 3
    assert result.summary.failed_runs == 0
    assert result.summary.cost_run_count == 3
    assert result.summary.mean_final_cost is not None
    assert result.summary.min_final_cost is not None
    assert result.summary.max_final_cost is not None
    assert result.summary.std_final_cost is not None
    assert result.summary.status_counts == (("SCHEDULED", 3),)
    assert [run.seed for run in result.runs] == [1, 2, 3]
    assert len(result.metrics) == 3
    service_result = EvaluationService.run_repeated_sa(
        problem,
        initial,
        seeds=[1],
        base_config=small_sa_config(),
    )
    assert len(service_result.runs) == 1
    service_summary = EvaluationService.summarize_runs(result.metrics)
    assert service_summary.total_runs == 3


def test_configuration_roundtrip_and_policy_modes():
    configuration = EngineConfiguration(
        capacity_factor=0.4,
        min_break_minutes=90,
        algorithm="FIRST_FIT",
        dsatur_max_search_nodes=1234,
        enable_simulated_annealing=True,
        sa_config=SimulatedAnnealingConfig(
            initial_temperature=50.0,
            minimum_temperature=0.2,
            cooling_rate=0.5,
            iterations_per_temperature=7,
            max_iterations=99,
            seed=42,
        ),
        room_sharing=RoomSharingPolicyConfiguration(
            mode=RoomSharingPolicyMode.ALLOWED_PAIRS,
            allowed_pairs=(("EX2", "EX1"),),
        ),
    )
    payload = configuration.to_dict()
    assert payload["room_sharing"]["allowed_pairs"] == [["EX1", "EX2"]]
    assert payload["enrollment_policy"] == {
        "mode": "REJECT_CROSS_COHORT",
        "status": "OFFICIAL_CROSS_COHORT_REJECTED",
    }
    legacy_payload = json.loads(json.dumps(payload))
    legacy_payload["enrollment_policy"] = {
        "allow_cross_cohort": True,
        "status": "APPROVED_EXCEPTION_RECORDED_BY_USER",
    }
    rebuilt = EngineConfiguration.from_dict(legacy_payload)
    assert rebuilt.to_dict()["enrollment_policy"] == {
        "mode": "REJECT_CROSS_COHORT",
        "status": "OFFICIAL_CROSS_COHORT_REJECTED",
    }
    rebuilt = EngineConfiguration.from_dict(json.loads(json.dumps(payload)))
    assert rebuilt.to_dict() == payload
    assert rebuilt.build_sharing_policy().name == "explicit-allowed-pairs"
    assert (
        EngineConfiguration(
            room_sharing=RoomSharingPolicyConfiguration(
                mode=RoomSharingPolicyMode.ALLOW_ALL
            )
        ).build_sharing_policy().name
        == "explicit-allow-all-sharing"
    )
    assert (
        EngineConfiguration(
            room_sharing=RoomSharingPolicyConfiguration(
                mode=RoomSharingPolicyMode.DENY_ALL
            )
        ).build_sharing_policy().name
        == "explicit-deny-all"
    )
    try:
        RoomSharingPolicyConfiguration(mode=RoomSharingPolicyMode.ALLOWED_PAIRS)
    except ValueError as error:
        assert "at least one" in str(error)
    else:
        raise AssertionError("ALLOWED_PAIRS without pairs must fail")
