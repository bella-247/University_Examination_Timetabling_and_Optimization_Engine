from dataclasses import dataclass, replace
from typing import Mapping, Sequence

from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.evaluation.metrics import EvaluationMetrics, evaluate_schedule
from scheduler.evaluation.reporting import (
    RepeatedRunSummary,
    compare_algorithms,
    summarize_repeated_runs,
)
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.optimization.simulated_annealing import (
    SimulatedAnnealingConfig,
    SimulatedAnnealingResult,
    run_simulated_annealing,
)
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.validation.schedule_validator import ScheduleValidator


@dataclass(frozen=True)
class RepeatedRunRecord:
    seed: int
    optimization_result: SimulatedAnnealingResult
    evaluation: EvaluationMetrics


@dataclass(frozen=True)
class RepeatedExperimentResult:
    runs: tuple[RepeatedRunRecord, ...]
    summary: RepeatedRunSummary

    @property
    def metrics(self) -> tuple[EvaluationMetrics, ...]:
        return tuple(run.evaluation for run in self.runs)


def run_repeated_sa_experiments(
    problem: SchedulingProblem,
    initial_timetable: Timetable,
    seeds: Sequence[int],
    base_config: SimulatedAnnealingConfig | None = None,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
) -> RepeatedExperimentResult:
    if not seeds:
        raise ValueError("At least one random seed is required.")
    config = base_config or SimulatedAnnealingConfig()
    validator = ScheduleValidator(
        problem,
        sharing_policy=sharing_policy,
        min_break_minutes=min_break_minutes,
    )
    records: list[RepeatedRunRecord] = []
    for seed in seeds:
        seed_config = replace(config, seed=seed)
        optimization = run_simulated_annealing(
            problem,
            initial_timetable,
            config=seed_config,
            sharing_policy=sharing_policy,
            objective_config=objective_config,
            min_break_minutes=min_break_minutes,
        )
        validation = validator.validate(optimization.timetable)
        metrics = evaluate_schedule(
            problem,
            optimization.timetable,
            algorithm="DSATUR+SA",
            validation_report=validation,
            objective_config=objective_config,
            min_break_minutes=min_break_minutes,
            execution_time_seconds=optimization.statistics.elapsed_seconds,
            iterations=optimization.statistics.iterations,
            allocation_calls=optimization.statistics.allocation_calls,
            initial_objective_total=optimization.initial_objective.total,
            final_objective_total=(
                optimization.best_objective.total
                if optimization.ok and validation.feasible
                else None
            ),
        )
        if not optimization.ok:
            metrics = replace(
                metrics,
                status=optimization.status,
                feasible=False,
            )
        records.append(
            RepeatedRunRecord(
                seed=seed,
                optimization_result=optimization,
                evaluation=metrics,
            )
        )
    metrics_list = [record.evaluation for record in records]
    return RepeatedExperimentResult(
        runs=tuple(records),
        summary=summarize_repeated_runs(metrics_list),
    )


class EvaluationService:
    @staticmethod
    def evaluate(
        problem: SchedulingProblem,
        timetable: Timetable,
        algorithm: str = "",
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
        **kwargs,
    ) -> EvaluationMetrics:
        return evaluate_schedule(
            problem,
            timetable,
            algorithm=algorithm,
            sharing_policy=sharing_policy,
            objective_config=objective_config,
            min_break_minutes=min_break_minutes,
            **kwargs,
        )

    @staticmethod
    def compare(
        results: Mapping[str, EvaluationMetrics] | Sequence[EvaluationMetrics],
    ) -> list[dict[str, object]]:
        return compare_algorithms(results)

    @staticmethod
    def summarize_runs(
        runs: Sequence[EvaluationMetrics],
    ) -> RepeatedRunSummary:
        return summarize_repeated_runs(runs)

    @staticmethod
    def run_repeated_sa(
        problem: SchedulingProblem,
        initial_timetable: Timetable,
        seeds: Sequence[int],
        base_config: SimulatedAnnealingConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
    ) -> RepeatedExperimentResult:
        return run_repeated_sa_experiments(
            problem,
            initial_timetable,
            seeds,
            base_config=base_config,
            sharing_policy=sharing_policy,
            objective_config=objective_config,
            min_break_minutes=min_break_minutes,
        )
