import pytest

from scheduler.algorithms import run_dsatur
from scheduler.domain.enums import SchedulingStatus
from scheduler.optimization.great_deluge import (
    GreatDelugeConfig,
    GreatDelugeOptimizer,
    run_great_deluge,
)
from scheduler.optimization.simulated_annealing import (
    SimulatedAnnealingConfig,
    run_simulated_annealing,
)
from scheduler.validation import validate_timetable
from tests.helpers import basic_problem


def test_great_deluge_config_validation():
    with pytest.raises(ValueError, match="max_iterations"):
        GreatDelugeConfig(max_iterations=0)
    with pytest.raises(ValueError, match="initial_level_offset"):
        GreatDelugeConfig(initial_level_offset=-0.1)
    with pytest.raises(ValueError, match="decay_rate"):
        GreatDelugeConfig(decay_rate=0.0)
    with pytest.raises(ValueError, match="target_cost"):
        GreatDelugeConfig(target_cost=-1.0)


def test_great_deluge_is_reproducible_and_valid():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    config = GreatDelugeConfig(
        max_iterations=8,
        initial_level_offset=0.1,
        seed=11,
    )
    first = run_great_deluge(problem, initial, config)
    second = GreatDelugeOptimizer(
        problem,
        initial_timetable=initial,
        config=config,
    ).optimize()
    for result in (first, second):
        assert result.status is SchedulingStatus.SCHEDULED
        assert result.ok
        assert result.statistics.algorithm == "GREAT_DELUGE"
        assert result.best_cost <= result.initial_cost
        assert result.best_cost <= result.final_cost
        assert result.iterations == 8
        assert len(result.history) == 8
        assert validate_timetable(problem, result.timetable).feasible
    assert first.timetable == second.timetable
    assert first.history == second.history
    assert first.final_cost == pytest.approx(second.final_cost)


def test_great_deluge_rejects_unscheduled_initial_timetable():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable.model_copy(
        update={"status": SchedulingStatus.INFEASIBLE}
    )
    result = run_great_deluge(
        problem,
        initial,
        GreatDelugeConfig(max_iterations=2, seed=0),
    )
    assert result.status is SchedulingStatus.INVALID_INPUT
    assert result.reason_code == "INITIAL_TIMETABLE_NOT_SCHEDULED"


def test_great_deluge_and_sa_share_fair_comparison_environment():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    sa = run_simulated_annealing(
        problem,
        initial,
        SimulatedAnnealingConfig(
            initial_temperature=20.0,
            minimum_temperature=0.1,
            cooling_rate=0.7,
            iterations_per_temperature=2,
            max_iterations=10,
            seed=7,
        ),
    )
    gd = run_great_deluge(
        problem,
        initial,
        GreatDelugeConfig(
            max_iterations=10,
            initial_level_offset=0.1,
            seed=7,
        ),
    )
    assert sa.ok and gd.ok
    assert sa.iterations == gd.iterations == 10
    assert sa.initial_cost == pytest.approx(gd.initial_cost)
    assert validate_timetable(problem, sa.timetable).feasible
    assert validate_timetable(problem, gd.timetable).feasible


def test_great_deluge_initial_level_never_starts_below_target_cost():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    result = run_great_deluge(
        problem,
        initial,
        GreatDelugeConfig(
            max_iterations=5,
            initial_level_offset=0.05,
            target_cost=20.0,
            seed=0,
        ),
    )
    assert result.ok
    assert result.history[0].temperature == pytest.approx(20.0)
    assert all(entry.temperature >= 20.0 for entry in result.history)

