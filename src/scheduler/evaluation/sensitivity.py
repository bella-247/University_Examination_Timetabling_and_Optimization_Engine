import csv
import json
from argparse import ArgumentParser
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from statistics import fmean, pstdev
from typing import Any, Sequence

from scheduler.evaluation.benchmarks import (
    DEFAULT_SA_SEEDS,
    BenchmarkRunRecord,
    default_benchmark_sa_config,
    run_benchmark,
    run_scenario_benchmark,
)
from scheduler.infrastructure.configuration import RoomSharingPolicyMode
from scheduler.optimization.objective import (
    ObjectiveConfig,
    ObjectiveWeights,
)
from scheduler.optimization.simulated_annealing import SimulatedAnnealingConfig


@dataclass(frozen=True)
class SensitivityVariant:
    name: str
    parameter_group: str
    description: str
    dataset_name: str = "medium"
    scenario_names: tuple[str, ...] = ()
    sa_config: SimulatedAnnealingConfig | None = None
    sharing_policy_mode: RoomSharingPolicyMode = (
        RoomSharingPolicyMode.DENY_ALL
    )
    sharing_policy_override: RoomSharingPolicyMode | None = None
    capacity_factor: float = 0.5
    min_break_minutes: int = 120
    dsatur_max_search_nodes: int = 10_000
    objective_config: ObjectiveConfig | None = None


@dataclass(frozen=True)
class SensitivityVariantResult:
    name: str
    parameter_group: str
    description: str
    settings: dict[str, Any]
    record_count: int
    feasible_count: int
    failed_count: int
    status_counts: dict[str, int]
    mean_objective_total: float | None
    min_objective_total: float | None
    max_objective_total: float | None
    std_objective_total: float | None
    mean_runtime_seconds: float
    mean_iterations: float
    records: tuple[BenchmarkRunRecord, ...] = ()

    def summary_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "parameter_group": self.parameter_group,
            "description": self.description,
            "settings": self.settings,
            "record_count": self.record_count,
            "feasible_count": self.feasible_count,
            "failed_count": self.failed_count,
            "status_counts": self.status_counts,
            "mean_objective_total": self.mean_objective_total,
            "min_objective_total": self.min_objective_total,
            "max_objective_total": self.max_objective_total,
            "std_objective_total": self.std_objective_total,
            "mean_runtime_seconds": self.mean_runtime_seconds,
            "mean_iterations": self.mean_iterations,
        }


def _objective_settings(config: ObjectiveConfig) -> dict[str, Any]:
    weights = config.weights
    return {
        "weights": {
            "fairness": weights.fairness,
            "utilization": weights.utilization,
            "fragmentation": weights.fragmentation,
            "convenience": weights.convenience,
            "compactness": weights.compactness,
        },
        "fairness_round_unit": config.fairness_round_unit,
        "max_exams_per_student_per_day": config.max_exams_per_student_per_day,
        "same_day_gap_threshold_minutes": config.same_day_gap_threshold_minutes,
        "convenience_load_weight": config.convenience_load_weight,
        "convenience_gap_weight": config.convenience_gap_weight,
        "compactness_day_weight": config.compactness_day_weight,
        "compactness_span_weight": config.compactness_span_weight,
    }


def _sa_settings(config: SimulatedAnnealingConfig) -> dict[str, Any]:
    return {
        "initial_temperature": config.initial_temperature,
        "minimum_temperature": config.minimum_temperature,
        "cooling_rate": config.cooling_rate,
        "iterations_per_temperature": config.iterations_per_temperature,
        "max_iterations": config.max_iterations,
    }


def default_sensitivity_variants(
    base_sa_config: SimulatedAnnealingConfig | None = None,
    dataset_name: str = "medium",
) -> tuple[SensitivityVariant, ...]:
    base_sa = base_sa_config or default_benchmark_sa_config()
    base_objective = ObjectiveConfig()
    return (
        SensitivityVariant(
            name="baseline",
            parameter_group="baseline",
            description="Documented experimental defaults.",
            dataset_name=dataset_name,
            sa_config=base_sa,
        ),
        SensitivityVariant(
            name="fairness_weight_zero",
            parameter_group="objective_weights",
            description="Remove fairness weight while keeping other weights at 1.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            objective_config=ObjectiveConfig(
                weights=ObjectiveWeights(fairness=0.0)
            ),
        ),
        SensitivityVariant(
            name="fairness_weight_double",
            parameter_group="objective_weights",
            description="Double fairness weight while keeping other weights at 1.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            objective_config=ObjectiveConfig(
                weights=ObjectiveWeights(fairness=2.0)
            ),
        ),
        SensitivityVariant(
            name="fairness_round_day",
            parameter_group="fairness_round_unit",
            description="Use day instead of timeslot as fairness round unit.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            objective_config=ObjectiveConfig(fairness_round_unit="day"),
        ),
        SensitivityVariant(
            name="tight_convenience_thresholds",
            parameter_group="convenience_thresholds",
            description=(
                "Limit students to one examination per day and use a "
                "90-minute same-day gap threshold."
            ),
            dataset_name=dataset_name,
            sa_config=base_sa,
            objective_config=ObjectiveConfig(
                max_exams_per_student_per_day=1,
                same_day_gap_threshold_minutes=90,
            ),
        ),
        SensitivityVariant(
            name="capacity_factor_040",
            parameter_group="capacity_factor",
            description="Reduce usable room capacity factor to 0.40.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            capacity_factor=0.4,
        ),
        SensitivityVariant(
            name="capacity_factor_060",
            parameter_group="capacity_factor",
            description="Increase usable room capacity factor to 0.60.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            capacity_factor=0.6,
        ),
        SensitivityVariant(
            name="search_limit_5",
            parameter_group="dsatur_search_limit",
            description="Limit DSatur to five search nodes.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            dsatur_max_search_nodes=5,
        ),
        SensitivityVariant(
            name="sa_budget_low",
            parameter_group="sa_parameters",
            description=(
                "Reduce SA iterations and cooling budget "
                "(20/0.8/5/50)."
            ),
            dataset_name=dataset_name,
            sa_config=replace(
                base_sa,
                initial_temperature=20.0,
                cooling_rate=0.8,
                iterations_per_temperature=5,
                max_iterations=50,
            ),
        ),
        SensitivityVariant(
            name="sa_budget_high",
            parameter_group="sa_parameters",
            description=(
                "Increase SA iterations and cooling budget "
                "(50/0.9/20/400)."
            ),
            dataset_name=dataset_name,
            sa_config=replace(
                base_sa,
                initial_temperature=50.0,
                cooling_rate=0.9,
                iterations_per_temperature=20,
                max_iterations=400,
            ),
        ),
        SensitivityVariant(
            name="sharing_policy_allow_all",
            parameter_group="sharing_policy",
            description="Allow all room sharing instead of deny all.",
            dataset_name=dataset_name,
            sa_config=base_sa,
            sharing_policy_mode=RoomSharingPolicyMode.ALLOW_ALL,
        ),
        SensitivityVariant(
            name="shared_room_allowed_pairs",
            parameter_group="sharing_policy",
            description=(
                "Shared-room scenario with explicit allowed pair policy."
            ),
            dataset_name="shared_room",
            scenario_names=("shared_room",),
            sa_config=base_sa,
            sharing_policy_override=RoomSharingPolicyMode.ALLOWED_PAIRS,
        ),
        SensitivityVariant(
            name="shared_room_deny_all",
            parameter_group="sharing_policy",
            description="Shared-room scenario with deny-all policy.",
            dataset_name="shared_room",
            scenario_names=("shared_room",),
            sa_config=base_sa,
            sharing_policy_override=RoomSharingPolicyMode.DENY_ALL,
        ),
    )


def _variant_settings(
    variant: SensitivityVariant,
    sa_config: SimulatedAnnealingConfig,
    objective: ObjectiveConfig,
) -> dict[str, Any]:
    return {
        "dataset": variant.dataset_name,
        "scenario_names": list(variant.scenario_names),
        "sharing_policy_mode": variant.sharing_policy_mode.value,
        "sharing_policy_override": (
            variant.sharing_policy_override.value
            if variant.sharing_policy_override is not None
            else None
        ),
        "capacity_factor": variant.capacity_factor,
        "min_break_minutes": variant.min_break_minutes,
        "dsatur_max_search_nodes": variant.dsatur_max_search_nodes,
        "objective": _objective_settings(objective),
        "simulated_annealing": _sa_settings(sa_config),
    }


def summarize_variant_records(
    variant: SensitivityVariant,
    records: Sequence[BenchmarkRunRecord],
    *,
    sa_config: SimulatedAnnealingConfig,
    objective: ObjectiveConfig,
) -> SensitivityVariantResult:
    status_counts: dict[str, int] = {}
    for record in records:
        status_counts[record.status] = status_counts.get(record.status, 0) + 1
    feasible = [record for record in records if record.feasible]
    costs = [record.objective_total for record in feasible]
    runtime = (
        fmean(record.runtime_seconds for record in records)
        if records
        else 0.0
    )
    iterations = (
        fmean(record.iterations for record in records)
        if records
        else 0.0
    )
    return SensitivityVariantResult(
        name=variant.name,
        parameter_group=variant.parameter_group,
        description=variant.description,
        settings=_variant_settings(variant, sa_config, objective),
        record_count=len(records),
        feasible_count=len(feasible),
        failed_count=len(records) - len(feasible),
        status_counts=dict(sorted(status_counts.items())),
        mean_objective_total=fmean(costs) if costs else None,
        min_objective_total=min(costs) if costs else None,
        max_objective_total=max(costs) if costs else None,
        std_objective_total=(
            pstdev(costs) if len(costs) > 1 else (0.0 if costs else None)
        ),
        mean_runtime_seconds=runtime,
        mean_iterations=iterations,
        records=tuple(records),
    )


def run_sensitivity_variant(
    variant: SensitivityVariant,
    seeds: Sequence[int],
    base_sa_config: SimulatedAnnealingConfig | None = None,
) -> SensitivityVariantResult:
    sa_config = variant.sa_config or base_sa_config or default_benchmark_sa_config()
    objective = variant.objective_config or ObjectiveConfig()
    if variant.scenario_names:
        records = run_scenario_benchmark(
            variant.scenario_names,
            sa_config=sa_config,
            sa_seeds=seeds,
            sharing_policy_override=variant.sharing_policy_override,
            include_baselines=True,
        )
    else:
        records = run_benchmark(
            (variant.dataset_name,),
            dsatur_max_search_nodes=variant.dsatur_max_search_nodes,
            sa_config=sa_config,
            sa_seeds=seeds,
            sharing_policy_mode=variant.sharing_policy_mode,
            capacity_factor=variant.capacity_factor,
            min_break_minutes=variant.min_break_minutes,
            objective_config=objective,
            include_baselines=False,
        )
    return summarize_variant_records(
        variant,
        records,
        sa_config=sa_config,
        objective=objective,
    )


def run_sensitivity_analysis(
    dataset_name: str = "medium",
    seeds: Sequence[int] = DEFAULT_SA_SEEDS,
    base_sa_config: SimulatedAnnealingConfig | None = None,
    variant_names: Sequence[str] | None = None,
) -> tuple[SensitivityVariantResult, ...]:
    if not seeds:
        raise ValueError("At least one SA seed is required.")
    variants = default_sensitivity_variants(base_sa_config, dataset_name)
    if variant_names is not None:
        requested = set(variant_names)
        known = {variant.name for variant in variants}
        unknown = sorted(requested - known)
        if unknown:
            raise ValueError(
                "Unknown sensitivity variant(s): " + ", ".join(unknown)
            )
        variants = tuple(
            variant for variant in variants if variant.name in requested
        )
    return tuple(
        run_sensitivity_variant(variant, seeds, base_sa_config)
        for variant in variants
    )


def export_sensitivity_json(
    results: Sequence[SensitivityVariantResult],
    file_path: str | Path,
    metadata: dict[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "metadata": metadata or {},
        "variants": [
            {
                **result.summary_dict(),
                "records": [record.as_dict() for record in result.records],
            }
            for result in results
        ],
    }
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=4, ensure_ascii=False)
    return path


def export_sensitivity_csv(
    results: Sequence[SensitivityVariantResult],
    file_path: str | Path,
    metadata: dict[str, Any] | None = None,
) -> Path:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata_json = json.dumps(metadata or {}, ensure_ascii=False)
    fieldnames = [
        "name",
        "parameter_group",
        "description",
        "record_count",
        "feasible_count",
        "failed_count",
        "status_counts_json",
        "mean_objective_total",
        "min_objective_total",
        "max_objective_total",
        "std_objective_total",
        "mean_runtime_seconds",
        "mean_iterations",
        "settings_json",
        "metadata_json",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            summary = result.summary_dict()
            writer.writerow(
                {
                    "name": summary["name"],
                    "parameter_group": summary["parameter_group"],
                    "description": summary["description"],
                    "record_count": summary["record_count"],
                    "feasible_count": summary["feasible_count"],
                    "failed_count": summary["failed_count"],
                    "status_counts_json": json.dumps(
                        summary["status_counts"], ensure_ascii=False
                    ),
                    "mean_objective_total": summary["mean_objective_total"],
                    "min_objective_total": summary["min_objective_total"],
                    "max_objective_total": summary["max_objective_total"],
                    "std_objective_total": summary["std_objective_total"],
                    "mean_runtime_seconds": summary["mean_runtime_seconds"],
                    "mean_iterations": summary["mean_iterations"],
                    "settings_json": json.dumps(
                        summary["settings"], ensure_ascii=False
                    ),
                    "metadata_json": metadata_json,
                }
            )
    return path


def _build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        description="Run one-parameter-group sensitivity experiments."
    )
    parser.add_argument("--dataset", default="medium")
    parser.add_argument("--variants", nargs="+", default=None)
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
        default=Path("results/sensitivity"),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.sa_seeds:
        try:
            seeds = tuple(
                int(token.strip())
                for token in args.sa_seeds.split(",")
                if token.strip()
            )
        except ValueError as error:
            raise ValueError(
                "Seeds must be comma-separated integers."
            ) from error
        if not seeds:
            raise ValueError("At least one SA seed is required.")
    else:
        seeds = DEFAULT_SA_SEEDS
    sa_config = SimulatedAnnealingConfig(
        initial_temperature=args.sa_initial_temperature,
        minimum_temperature=args.sa_minimum_temperature,
        cooling_rate=args.sa_cooling_rate,
        iterations_per_temperature=args.sa_iterations_per_temperature,
        max_iterations=args.sa_max_iterations,
        seed=args.sa_seed,
    )
    results = run_sensitivity_analysis(
        dataset_name=args.dataset,
        seeds=seeds,
        base_sa_config=sa_config,
        variant_names=args.variants,
    )
    metadata = {
        "dataset": args.dataset,
        "sa_seeds": list(seeds),
        "base_sa_config": asdict(sa_config),
        "method": (
            "One parameter group changed at a time from documented defaults; "
            "all SA runs use distinct seeds."
        ),
    }
    export_sensitivity_json(
        results,
        args.output_dir / "sensitivity_results.json",
        metadata=metadata,
    )
    export_sensitivity_csv(
        results,
        args.output_dir / "sensitivity_results.csv",
        metadata=metadata,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
