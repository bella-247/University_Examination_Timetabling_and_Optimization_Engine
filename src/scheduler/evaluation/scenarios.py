from argparse import ArgumentParser
from pathlib import Path
from typing import Sequence

from scheduler.data.benchmark_scenarios import (
    BENCHMARK_SCENARIOS,
    list_benchmark_scenarios,
)
from scheduler.data.exporter import (
    export_benchmark_records_csv,
    export_benchmark_records_json,
)
from scheduler.evaluation.benchmarks import (
    DEFAULT_SA_SEEDS,
    _parse_seeds,
    default_benchmark_sa_config,
    run_scenario_benchmark,
)
from scheduler.optimization.simulated_annealing import SimulatedAnnealingConfig


def scenario_metadata() -> dict[str, dict[str, object]]:
    return {
        spec.name: {
            "description": spec.description,
            "sharing_policy": spec.sharing_policy,
            "capacity_factor": spec.capacity_factor,
            "max_search_nodes": spec.max_search_nodes,
            "min_break_minutes": spec.min_break_minutes,
            "expected_feasible": spec.expected_feasible,
            "expected_reason_code": spec.expected_reason_code,
        }
        for spec in BENCHMARK_SCENARIOS
    }


def _build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        description=(
            "Run targeted feasibility, policy, and edge-case benchmark "
            "scenarios."
        )
    )
    parser.add_argument(
        "--scenarios",
        nargs="+",
        default=None,
        choices=list_benchmark_scenarios(),
    )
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
        default=Path("results/scenarios"),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    seeds = (
        _parse_seeds(args.sa_seeds)
        if args.sa_seeds
        else DEFAULT_SA_SEEDS
    )
    sa_config = SimulatedAnnealingConfig(
        initial_temperature=args.sa_initial_temperature,
        minimum_temperature=args.sa_minimum_temperature,
        cooling_rate=args.sa_cooling_rate,
        iterations_per_temperature=args.sa_iterations_per_temperature,
        max_iterations=args.sa_max_iterations,
        seed=args.sa_seed,
    )
    records = run_scenario_benchmark(
        args.scenarios,
        sa_config=sa_config,
        sa_seeds=seeds,
    )
    metadata = {
        "measurement": (
            "runtime is wall-clock time for one untraced "
            "SchedulingService.run; peak_memory_bytes is tracemalloc peak "
            "Python allocation measured in a separate identical run"
        ),
        "sa_seeds": list(seeds),
        "sa_initial_temperature": args.sa_initial_temperature,
        "sa_minimum_temperature": args.sa_minimum_temperature,
        "sa_cooling_rate": args.sa_cooling_rate,
        "sa_iterations_per_temperature": args.sa_iterations_per_temperature,
        "sa_max_iterations": args.sa_max_iterations,
        "scenarios": scenario_metadata(),
    }
    export_benchmark_records_json(
        records,
        args.output_dir / "scenario_results.json",
        metadata=metadata,
    )
    export_benchmark_records_csv(
        records,
        args.output_dir / "scenario_results.csv",
        metadata=metadata,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
