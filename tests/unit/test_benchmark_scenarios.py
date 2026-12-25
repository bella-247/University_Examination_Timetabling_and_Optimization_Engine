import json
from pathlib import Path

import pytest

from scheduler.data.benchmark_scenarios import (
    BENCHMARK_SCENARIOS,
    generate_benchmark_scenario,
    get_benchmark_scenario,
    list_benchmark_scenarios,
)
from scheduler.data.loader import load_dataset
from scheduler.evaluation.benchmarks import (
    DEFAULT_SA_SEEDS,
    run_benchmark,
    run_scenario_benchmark,
)
from scheduler.evaluation.scenarios import main as scenarios_main
from scheduler.infrastructure import (
    EngineConfiguration,
    RoomSharingPolicyConfiguration,
    RoomSharingPolicyMode,
)
from scheduler.optimization import SimulatedAnnealingConfig
from scheduler.preparation import build_scheduling_problem
from scheduler.services import SchedulingService


def short_sa_config(seed: int = 0) -> SimulatedAnnealingConfig:
    return SimulatedAnnealingConfig(
        initial_temperature=10.0,
        minimum_temperature=0.1,
        cooling_rate=0.8,
        iterations_per_temperature=1,
        max_iterations=1,
        seed=seed,
    )


def test_benchmark_scenarios_are_deterministic_committed_and_cover_required_types():
    names = list_benchmark_scenarios()
    assert len(names) >= 10
    assert {
        "standard",
        "low_conflict",
        "high_conflict",
        "shared_room",
        "availability_patterns",
        "eligibility_restrictions",
        "infeasible",
        "search_limit",
        "zero_enrollment",
        "room_capacities",
        "cohort_distributions",
    }.issubset(names)
    assert len(set(names)) == len(names)
    for spec in BENCHMARK_SCENARIOS:
        generated = generate_benchmark_scenario(spec.name)
        assert generated == generate_benchmark_scenario(spec.name)
        committed = load_dataset(
            Path("data/benchmarks/scenarios") / f"{spec.name}.json"
        )
        assert committed == generated
        assert generated.examinations
        assert generated.rooms


def test_unknown_benchmark_scenario_is_rejected():
    with pytest.raises(ValueError, match="Available:"):
        get_benchmark_scenario("does-not-exist")


def test_shared_room_scenario_requires_an_explicit_sharing_policy():
    dataset = generate_benchmark_scenario("shared_room")
    problem = build_scheduling_problem(dataset)
    allowed_config = EngineConfiguration(
        room_sharing=RoomSharingPolicyConfiguration(
            mode=RoomSharingPolicyMode.ALLOWED_PAIRS,
            allowed_pairs=(("EX1", "EX2"),),
        )
    )
    allowed = SchedulingService(problem, allowed_config).run(
        algorithm="DSATUR",
        optimize=False,
    )
    assert allowed.ok
    assert allowed.feasible
    assert set(allowed.timetable.assignments) == {"EX1", "EX2"}

    denied_config = EngineConfiguration(
        room_sharing=RoomSharingPolicyConfiguration(
            mode=RoomSharingPolicyMode.DENY_ALL
        )
    )
    denied = SchedulingService(problem, denied_config).run(
        algorithm="DSATUR",
        optimize=False,
    )
    assert not denied.ok
    assert denied.status.value == "INFEASIBLE"


def test_scenario_harness_retains_failed_statuses_and_records_zero_enrollment(
    tmp_path,
):
    records = run_scenario_benchmark(
        ("standard", "shared_room", "infeasible", "search_limit", "zero_enrollment"),
        sa_config=short_sa_config(),
        sa_seeds=(0, 1),
    )
    by_key = {
        (record.dataset, record.algorithm, record.seed): record
        for record in records
    }
    assert by_key[("standard", "FIRST_FIT", None)].status == "SCHEDULED"
    assert by_key[("standard", "DSATUR+SA", 1)].status == "SCHEDULED"
    assert by_key[("shared_room", "DSATUR+SA", 0)].feasible
    assert by_key[("shared_room", "DSATUR", None)].policy_status == "ALLOWED"

    infeasible = by_key[("infeasible", "DSATUR", None)]
    assert infeasible.status == "INFEASIBLE"
    assert infeasible.reason_code == "INFEASIBLE"
    assert infeasible.feasible is False
    assert not any(
        record.dataset == "infeasible"
        and record.algorithm == "DSATUR+SA"
        for record in records
    )
    assert by_key[("infeasible", "FIRST_FIT", None)].status == (
        "SEARCH_LIMIT_REACHED"
    )
    assert by_key[("search_limit", "DSATUR", None)].status == (
        "SEARCH_LIMIT_REACHED"
    )
    zero = by_key[("zero_enrollment", "DSATUR", None)]
    assert zero.scheduled_examinations == 3
    assert zero.unscheduled_examinations == 0

    output_dir = tmp_path / "scenarios"
    code = scenarios_main(
        [
            "--scenarios",
            "standard",
            "--sa-seeds",
            "0",
            "--sa-max-iterations",
            "1",
            "--sa-iterations-per-temperature",
            "1",
            "--output-dir",
            str(output_dir),
        ]
    )
    assert code == 0
    payload = json.loads(
        (output_dir / "scenario_results.json").read_text(encoding="utf-8")
    )
    assert payload["metadata"]["sa_seeds"] == [0]
    assert "standard" in payload["metadata"]["scenarios"]
    assert len(payload["benchmarks"]) == 3
    assert (output_dir / "scenario_results.csv").exists()


def test_benchmark_harness_defaults_to_ten_sa_seeds():
    assert DEFAULT_SA_SEEDS == tuple(range(10))
    records = run_benchmark(
        ("small",),
        sa_config=short_sa_config(),
    )
    sa_records = [
        record for record in records if record.algorithm == "DSATUR+SA"
    ]
    assert [record.seed for record in sa_records] == list(range(10))
    assert len(records) == 12
