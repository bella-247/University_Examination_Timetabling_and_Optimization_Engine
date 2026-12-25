from dataclasses import dataclass
from statistics import fmean, pstdev
from typing import Mapping, Sequence

from scheduler.evaluation.metrics import EvaluationMetrics


@dataclass(frozen=True)
class RepeatedRunSummary:
    total_runs: int
    scheduled_runs: int
    failed_runs: int
    status_counts: tuple[tuple[str, int], ...] = ()
    cost_run_count: int = 0
    mean_final_cost: float | None = None
    min_final_cost: float | None = None
    max_final_cost: float | None = None
    std_final_cost: float | None = None
    mean_execution_time: float = 0.0
    improved_run_count: int = 0

    def as_dict(self) -> dict[str, object]:
        return {
            "total_runs": self.total_runs,
            "scheduled_runs": self.scheduled_runs,
            "failed_runs": self.failed_runs,
            "status_counts": dict(self.status_counts),
            "cost_run_count": self.cost_run_count,
            "mean_final_cost": self.mean_final_cost,
            "min_final_cost": self.min_final_cost,
            "max_final_cost": self.max_final_cost,
            "std_final_cost": self.std_final_cost,
            "mean_execution_time": self.mean_execution_time,
            "improved_run_count": self.improved_run_count,
        }


def evaluate_metrics_row(metrics: EvaluationMetrics) -> dict[str, object]:
    return metrics.as_dict()


def compare_algorithms(
    results: Mapping[str, EvaluationMetrics] | Sequence[EvaluationMetrics],
) -> list[dict[str, object]]:
    if isinstance(results, Mapping):
        rows: list[dict[str, object]] = []
        for name, metrics in results.items():
            row = metrics.as_dict()
            if not row["algorithm"]:
                row["algorithm"] = name
            rows.append(row)
        return rows
    return [metrics.as_dict() for metrics in results]


def summarize_repeated_runs(
    runs: Sequence[EvaluationMetrics],
) -> RepeatedRunSummary:
    status_counts: dict[str, int] = {}
    for run in runs:
        key = run.status.value
        status_counts[key] = status_counts.get(key, 0) + 1
    scheduled_runs = sum(
        1 for run in runs if run.status.value == "SCHEDULED"
    )
    successful_costs = [
        run.final_objective_total
        for run in runs
        if run.status.value == "SCHEDULED"
        and run.final_objective_total is not None
    ]
    cost_run_count = len(successful_costs)
    mean_cost = fmean(successful_costs) if successful_costs else None
    min_cost = min(successful_costs) if successful_costs else None
    max_cost = max(successful_costs) if successful_costs else None
    std_cost = pstdev(successful_costs) if len(successful_costs) > 1 else (
        0.0 if successful_costs else None
    )
    mean_time = (
        fmean(run.execution_time_seconds for run in runs) if runs else 0.0
    )
    improved = sum(
        1
        for run in runs
        if run.status.value == "SCHEDULED"
        and run.improvement_percentage is not None
        and run.improvement_percentage > 0
    )
    return RepeatedRunSummary(
        total_runs=len(runs),
        scheduled_runs=scheduled_runs,
        failed_runs=len(runs) - scheduled_runs,
        status_counts=tuple(sorted(status_counts.items())),
        cost_run_count=cost_run_count,
        mean_final_cost=mean_cost,
        min_final_cost=min_cost,
        max_final_cost=max_cost,
        std_final_cost=std_cost,
        mean_execution_time=mean_time,
        improved_run_count=improved,
    )
