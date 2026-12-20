from argparse import ArgumentParser, Namespace
from dataclasses import dataclass, replace
from pathlib import Path
from time import perf_counter
from tracemalloc import get_traced_memory, start, stop
from typing import Sequence

from scheduler.data.benchmark_scenarios import (
    generate_benchmark_scenario,
    get_benchmark_scenario,
    list_benchmark_scenarios,
)
from scheduler.domain.enums import SchedulingStatus
from scheduler.data.benchmarks import (
    generate_benchmark_dataset,
    get_benchmark_spec,
    list_benchmark_datasets,
)
from scheduler.data.exporter import (
    export_benchmark_records_csv,
    export_benchmark_records_json,
)
from scheduler.infrastructure.configuration import (
    EngineConfiguration,
    RoomSharingPolicyConfiguration,
    RoomSharingPolicyMode,
)
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.optimization.simulated_annealing import SimulatedAnnealingConfig
from scheduler.preparation.problem_builder import build_scheduling_problem
from scheduler.services.scheduling_service import SchedulingService


@dataclass(frozen=True)
class BenchmarkRunRecord:
    dataset: str
    size: str
    algorithm: str
    seed: int | None
    status: str
    reason_code: str
    feasible: bool
    scheduled_examinations: int
    unscheduled_examinations: int
    objective_total: float
    fairness: float
    utilization: float
    fragmentation: float
    convenience: float
    compactness: float
    runtime_seconds: float
    search_nodes: int
    iterations: int
    allocation_calls: int
    peak_memory_bytes: int
    sharing_policy: str = ""
    capacity_factor: float = 0.5
    policy_status: str = ""

    def as_dict(self) -> dict[str, object]:
        return {
            "dataset": self.dataset,
            "size": self.size,
            "algorithm": self.algorithm,
            "seed": self.seed,
            "status": self.status,
            "reason_code": self.reason_code,
            "feasible": self.feasible,
            "scheduled_examinations": self.scheduled_examinations,
            "unscheduled_examinations": self.unscheduled_examinations,
            "objective_total": self.objective_total,
            "fairness": self.fairness,
            "utilization": self.utilization,
            "fragmentation": self.fragmentation,
            "convenience": self.convenience,
            "compactness": self.compactness,
            "runtime_seconds": self.runtime_seconds,
            "search_nodes": self.search_nodes,
            "iterations": self.iterations,
            "allocation_calls": self.allocation_calls,
            "peak_memory_bytes": self.peak_memory_bytes,
            "sharing_policy": self.sharing_policy,
            "capacity_factor": self.capacity_factor,
            "policy_status": self.policy_status,
        }


DEFAULT_SA_SEEDS = tuple(range(10))


def default_benchmark_sa_config(seed: int = 0) -> SimulatedAnnealingConfig:
    return SimulatedAnnealingConfig(
        initial_temperature=50.0,
        minimum_temperature=0.1,
        cooling_rate=0.9,
        iterations_per_temperature=10,
        max_iterations=200,
        seed=seed,
    )


def _record_run(
    run,
    *,
    dataset_name: str,
    size: str,
    algorithm: str,
    seed: int | None,
    runtime_seconds: float,
    peak_memory_bytes: int,
    sharing_policy: str = "",
    capacity_factor: float = 0.5,
) -> BenchmarkRunRecord:
    metrics = run.evaluation
    return BenchmarkRunRecord(
        dataset=dataset_name,
        size=size,
        algorithm=algorithm,
        seed=seed,
        status=run.status.value,
        reason_code=run.reason_code,
        feasible=run.feasible,
        scheduled_examinations=metrics.scheduled_examinations,
        unscheduled_examinations=metrics.unscheduled_examinations,
        objective_total=metrics.objective_total,
        fairness=metrics.fairness,
        utilization=metrics.utilization,
        fragmentation=metrics.fragmentation,
        convenience=metrics.convenience,
        compactness=metrics.compactness,
        runtime_seconds=runtime_seconds,
        search_nodes=metrics.search_nodes,
        iterations=metrics.iterations,
        allocation_calls=metrics.allocation_calls,
        peak_memory_bytes=peak_memory_bytes,
        sharing_policy=sharing_policy,
        capacity_factor=capacity_factor,
        policy_status=metrics.policy_status,
    )


def _timed_run(service: SchedulingService, algorithm: str, optimize: bool):
    started = perf_counter()
    run = service.run(algorithm=algorithm, optimize=optimize)
    return run, perf_counter() - started


def _peak_memory_run(
    problem,
    configuration: EngineConfiguration,
    algorithm: str,
    optimize: bool,
) -> int:
    service = SchedulingService(problem, configuration)
    start()
    try:
        service.run(algorithm=algorithm, optimize=optimize)
        _, peak = get_traced_memory()
    finally:
        stop()
    return peak


def _run_dataset_benchmark(
    dataset_name: str,
    size_label: str,
    dataset,
    *,
    dsatur_max_search_nodes: int,
    base_sa_config: SimulatedAnnealingConfig,
    seed_values: tuple[int, ...],
    sharing_policy: RoomSharingPolicyConfiguration,
    capacity_factor: float,
    min_break_minutes: int,
    objective_config: ObjectiveConfig,
    include_baselines: bool = True,
) -> list[BenchmarkRunRecord]:
    problem = build_scheduling_problem(
        dataset,
        capacity_factor=capacity_factor,
    )
    sharing_mode = sharing_policy.mode.value
    base_configuration = EngineConfiguration(
        capacity_factor=capacity_factor,
        min_break_minutes=min_break_minutes,
        algorithm="DSATUR",
        dsatur_max_search_nodes=dsatur_max_search_nodes,
        enable_simulated_annealing=False,
        sa_config=replace(base_sa_config, seed=seed_values[0]),
        objective_config=objective_config,
        room_sharing=sharing_policy,
    )
    records: list[BenchmarkRunRecord] = []
    stop_after_baselines = False
    if include_baselines:
        baseline_service = SchedulingService(problem, base_configuration)
        for algorithm, optimize in (
            ("FIRST_FIT", False),
            ("DSATUR", False),
        ):
            run, elapsed = _timed_run(
                baseline_service,
                algorithm,
                optimize,
            )
            peak = _peak_memory_run(
                problem,
                base_configuration,
                algorithm,
                optimize,
            )
            records.append(
                _record_run(
                    run,
                    dataset_name=dataset_name,
                    size=size_label,
                    algorithm=algorithm,
                    seed=None,
                    runtime_seconds=elapsed,
                    peak_memory_bytes=peak,
                    sharing_policy=sharing_mode,
                    capacity_factor=capacity_factor,
                )
            )
            if algorithm == "DSATUR":
                stop_after_baselines = (
                    run.status is SchedulingStatus.INFEASIBLE
                )
    if stop_after_baselines:
        return records
    for seed in seed_values:
        sa_configuration = replace(
            base_configuration,
            enable_simulated_annealing=True,
            sa_config=replace(base_sa_config, seed=seed),
        )
        service = SchedulingService(problem, sa_configuration)
        run, elapsed = _timed_run(
            service,
            "DSATUR",
            True,
        )
        peak = _peak_memory_run(
            problem,
            sa_configuration,
            "DSATUR",
            True,
        )
        records.append(
            _record_run(
                run,
                dataset_name=dataset_name,
                size=size_label,
                algorithm="DSATUR+SA",
                seed=seed,
                runtime_seconds=elapsed,
                peak_memory_bytes=peak,
                sharing_policy=sharing_mode,
                capacity_factor=capacity_factor,
            )
        )
    return records


def run_benchmark(
    dataset_names: Sequence[str] | None = None,
    *,
    dsatur_max_search_nodes: int = 10_000,
    sa_config: SimulatedAnnealingConfig | None = None,
    sa_seeds: Sequence[int] | None = None,
    sharing_policy_mode: RoomSharingPolicyMode = (
        RoomSharingPolicyMode.DENY_ALL
    ),
    capacity_factor: float = 0.5,
    min_break_minutes: int = 120,
    objective_config: ObjectiveConfig | None = None,
    include_baselines: bool = True,
) -> list[BenchmarkRunRecord]:
    names = tuple(dataset_names) if dataset_names is not None else (
        list_benchmark_datasets()
    )
    base_sa_config = sa_config or default_benchmark_sa_config()
    seed_values = (
        tuple(sa_seeds)
        if sa_seeds is not None
        else DEFAULT_SA_SEEDS
    )
    if not seed_values:
        raise ValueError("At least one SA seed is required.")
    objective = objective_config or ObjectiveConfig()
    sharing_config = RoomSharingPolicyConfiguration(
        mode=sharing_policy_mode
    )
    records: list[BenchmarkRunRecord] = []
    for dataset_name in names:
        spec = get_benchmark_spec(dataset_name)
        dataset = generate_benchmark_dataset(spec.name)
        records.extend(
            _run_dataset_benchmark(
                spec.name,
                spec.size_label,
                dataset,
                dsatur_max_search_nodes=dsatur_max_search_nodes,
                base_sa_config=base_sa_config,
                seed_values=seed_values,
                sharing_policy=sharing_config,
                capacity_factor=capacity_factor,
                min_break_minutes=min_break_minutes,
                objective_config=objective,
                include_baselines=include_baselines,
            )
        )
    return records


def run_scenario_benchmark(
    scenario_names: Sequence[str] | None = None,
    *,
    sa_config: SimulatedAnnealingConfig | None = None,
    sa_seeds: Sequence[int] | None = None,
    sharing_policy_override: RoomSharingPolicyMode | None = None,
    include_baselines: bool = True,
) -> list[BenchmarkRunRecord]:
    names = (
        tuple(scenario_names)
        if scenario_names is not None
        else list_benchmark_scenarios()
    )
    base_sa_config = sa_config or default_benchmark_sa_config()
    seed_values = (
        tuple(sa_seeds)
        if sa_seeds is not None
        else DEFAULT_SA_SEEDS
    )
    if not seed_values:
        raise ValueError("At least one SA seed is required.")
    objective = ObjectiveConfig()
    records: list[BenchmarkRunRecord] = []
    for scenario_name in names:
        spec = get_benchmark_scenario(scenario_name)
        dataset = generate_benchmark_scenario(spec.name)
        mode = sharing_policy_override or RoomSharingPolicyMode(
            spec.sharing_policy
        )
        sharing_config = RoomSharingPolicyConfiguration(
            mode=mode,
            allowed_pairs=spec.allowed_pairs,
        )
        records.extend(
            _run_dataset_benchmark(
                spec.name,
                spec.size_label,
                dataset,
                dsatur_max_search_nodes=spec.max_search_nodes,
                base_sa_config=base_sa_config,
                seed_values=seed_values,
                sharing_policy=sharing_config,
                capacity_factor=spec.capacity_factor,
                min_break_minutes=spec.min_break_minutes,
                objective_config=objective,
                include_baselines=include_baselines,
            )
        )
    return records


def _parse_seeds(raw: str) -> tuple[int, ...]:
    try:
        seeds = tuple(int(token.strip()) for token in raw.split(",") if token.strip())
    except ValueError as error:
        raise ValueError("Seeds must be comma-separated integers.") from error
    if not seeds:
        raise ValueError("At least one SA seed is required.")
    return seeds


def _build_argument_parser() -> ArgumentParser:
    parser = ArgumentParser(
        description="Run deterministic small, medium, and large benchmarks."
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=None,
        choices=list_benchmark_datasets(),
    )
    parser.add_argument(
        "--sharing-policy",
        default=RoomSharingPolicyMode.DENY_ALL.value,
        choices=[
            RoomSharingPolicyMode.DENY_ALL.value,
            RoomSharingPolicyMode.ALLOW_ALL.value,
            RoomSharingPolicyMode.UNCONFIGURED.value,
        ],
    )
    parser.add_argument("--capacity-factor", type=float, default=0.5)
    parser.add_argument("--min-break-minutes", type=int, default=120)
    parser.add_argument("--max-search-nodes", type=int, default=10_000)
    parser.add_argument(
        "--sa-seeds",
        default=None,
        help=(
            "Comma-separated SA seeds. Defaults to ten deterministic seeds "
            "0 through 9."
        ),
    )
    parser.add_argument("--sa-initial-temperature", type=float, default=50.0)
    parser.add_argument("--sa-minimum-temperature", type=float, default=0.1)
    parser.add_argument("--sa-cooling-rate", type=float, default=0.9)
    parser.add_argument(
        "--sa-iterations-per-temperature",
        type=int,
        default=10,
    )
    parser.add_argument("--sa-max-iterations", type=int, default=200)
    parser.add_argument("--sa-seed", type=int, default=0)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/benchmarks"),
    )
    return parser


def _metadata_from_args(args: Namespace, seeds: tuple[int, ...]) -> dict[str, object]:
    return {
        "measurement": (
            "runtime is wall-clock time for one untraced "
            "SchedulingService.run; peak_memory_bytes is tracemalloc peak "
            "Python allocation measured in a separate identical run"
        ),
        "sharing_policy": args.sharing_policy,
        "capacity_factor": args.capacity_factor,
        "min_break_minutes": args.min_break_minutes,
        "dsatur_max_search_nodes": args.max_search_nodes,
        "sa_seeds": list(seeds),
        "sa_initial_temperature": args.sa_initial_temperature,
        "sa_minimum_temperature": args.sa_minimum_temperature,
        "sa_cooling_rate": args.sa_cooling_rate,
        "sa_iterations_per_temperature": args.sa_iterations_per_temperature,
        "sa_max_iterations": args.sa_max_iterations,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_argument_parser()
    args = parser.parse_args(argv)
    sa_config = SimulatedAnnealingConfig(
        initial_temperature=args.sa_initial_temperature,
        minimum_temperature=args.sa_minimum_temperature,
        cooling_rate=args.sa_cooling_rate,
        iterations_per_temperature=args.sa_iterations_per_temperature,
        max_iterations=args.sa_max_iterations,
        seed=args.sa_seed,
    )
    seeds = (
        _parse_seeds(args.sa_seeds)
        if args.sa_seeds
        else DEFAULT_SA_SEEDS
    )
    records = run_benchmark(
        args.datasets,
        dsatur_max_search_nodes=args.max_search_nodes,
        sa_config=sa_config,
        sa_seeds=seeds,
        sharing_policy_mode=RoomSharingPolicyMode(args.sharing_policy),
        capacity_factor=args.capacity_factor,
        min_break_minutes=args.min_break_minutes,
    )
    metadata = _metadata_from_args(args, seeds)
    export_benchmark_records_json(
        records,
        args.output_dir / "benchmark_results.json",
        metadata=metadata,
    )
    export_benchmark_records_csv(
        records,
        args.output_dir / "benchmark_results.csv",
        metadata=metadata,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
