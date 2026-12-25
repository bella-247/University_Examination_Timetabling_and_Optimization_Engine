from dataclasses import dataclass
from typing import Any

from scheduler.algorithms.base import AlgorithmResult
from scheduler.algorithms.dsatur import run_dsatur
from scheduler.algorithms.first_fit import run_first_fit
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.evaluation.metrics import EvaluationMetrics, evaluate_schedule
from scheduler.infrastructure.configuration import EngineConfiguration
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.optimization.simulated_annealing import (
    SimulatedAnnealingConfig,
    SimulatedAnnealingOptimizer,
    SimulatedAnnealingResult,
)
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.validation.schedule_validator import (
    ScheduleValidator,
    ValidationReport,
)


@dataclass(frozen=True)
class SchedulingRunResult:
    algorithm: str
    status: SchedulingStatus
    timetable: Timetable
    construction_result: AlgorithmResult | None
    optimization_result: SimulatedAnnealingResult | None
    validation_report: ValidationReport
    evaluation: EvaluationMetrics
    configuration_metadata: dict[str, Any]
    reason: str = ""
    reason_code: str = ""

    @property
    def ok(self) -> bool:
        return self.status is SchedulingStatus.SCHEDULED

    @property
    def feasible(self) -> bool:
        return self.evaluation.feasible

    @property
    def objective_total(self) -> float:
        return self.evaluation.objective_total


def _normalize_algorithm(algorithm: str) -> tuple[str, bool]:
    normalized = (
        algorithm.strip().upper().replace("-", "_").replace(" ", "_")
    )
    if normalized in {"FIRST_FIT", "FIRSTFIT"}:
        return "FIRST_FIT", False
    if normalized in {"DSATUR", "DSATUR_BACKTRACKING"}:
        return "DSATUR", False
    if normalized in {
        "SIMULATED_ANNEALING",
        "DSATUR_SA",
        "DSATUR+SA",
        "SA",
    }:
        return "DSATUR", True
    raise ValueError(
        f"Unknown scheduling algorithm '{algorithm}'. Use FIRST_FIT or DSATUR."
    )


class SchedulingService:
    def __init__(
        self,
        problem: SchedulingProblem,
        configuration: EngineConfiguration | None = None,
    ) -> None:
        self.problem = problem
        self.configuration = configuration or EngineConfiguration()

    def optimize(
        self,
        timetable: Timetable,
        sa_config: SimulatedAnnealingConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int | None = None,
    ) -> SimulatedAnnealingResult:
        policy = sharing_policy or self.configuration.build_sharing_policy()
        return SimulatedAnnealingOptimizer(
            self.problem,
            initial_timetable=timetable,
            config=sa_config or self.configuration.sa_config,
            sharing_policy=policy,
            objective_config=objective_config
            or self.configuration.objective_config,
            min_break_minutes=(
                self.configuration.min_break_minutes
                if min_break_minutes is None
                else min_break_minutes
            ),
        ).optimize()

    def validate(
        self,
        timetable: Timetable,
        sharing_policy: RoomSharingPolicy | None = None,
        min_break_minutes: int | None = None,
    ) -> ValidationReport:
        policy = sharing_policy or self.configuration.build_sharing_policy()
        return ScheduleValidator(
            self.problem,
            sharing_policy=policy,
            min_break_minutes=(
                self.configuration.min_break_minutes
                if min_break_minutes is None
                else min_break_minutes
            ),
        ).validate(timetable)

    def run(
        self,
        algorithm: str | None = None,
        optimize: bool | None = None,
        sa_config: SimulatedAnnealingConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int | None = None,
        max_search_nodes: int | None = None,
    ) -> SchedulingRunResult:
        selected_algorithm = algorithm or self.configuration.algorithm
        algorithm_name, implied_optimize = _normalize_algorithm(
            selected_algorithm
        )
        run_optimization = (
            implied_optimize
            or self.configuration.enable_simulated_annealing
            if optimize is None
            else optimize or implied_optimize
        )
        policy = sharing_policy or self.configuration.build_sharing_policy()
        objective_configuration = (
            objective_config or self.configuration.objective_config
        )
        break_minutes = (
            self.configuration.min_break_minutes
            if min_break_minutes is None
            else min_break_minutes
        )
        search_nodes = (
            self.configuration.dsatur_max_search_nodes
            if max_search_nodes is None
            else max_search_nodes
        )
        construction: AlgorithmResult
        if algorithm_name == "FIRST_FIT":
            construction = run_first_fit(
                self.problem,
                sharing_policy=policy,
                min_break_minutes=break_minutes,
            )
        else:
            construction = run_dsatur(
                self.problem,
                sharing_policy=policy,
                max_search_nodes=search_nodes,
                min_break_minutes=break_minutes,
                objective_config=objective_configuration,
            )

        final_timetable = construction.timetable
        final_status = construction.status
        reason = construction.reason
        reason_code = construction.reason_code
        optimization_result: SimulatedAnnealingResult | None = None
        optimization_accepted = False
        label = algorithm_name

        validator = ScheduleValidator(
            self.problem,
            sharing_policy=policy,
            min_break_minutes=break_minutes,
        )

        if run_optimization and construction.status is SchedulingStatus.SCHEDULED:
            label = f"{algorithm_name}+SA"
            try:
                optimization_result = self.optimize(
                    construction.timetable,
                    sa_config=sa_config,
                    sharing_policy=policy,
                    objective_config=objective_configuration,
                    min_break_minutes=break_minutes,
                )
            except Exception as error:
                final_timetable = construction.timetable
                final_status = construction.status
                reason_code = "OPTIMIZATION_EXCEPTION_TIMETABLE_PRESERVED"
                reason = (
                    "Simulated Annealing raised an exception; the "
                    "construction timetable is preserved. "
                    f"{error}"
                )
            else:
                if optimization_result.ok:
                    candidate_validation = validator.validate(
                        optimization_result.timetable
                    )
                    if candidate_validation.feasible:
                        final_timetable = optimization_result.timetable
                        final_status = SchedulingStatus.SCHEDULED
                        optimization_accepted = True
                        reason = ""
                        reason_code = ""
                    else:
                        final_timetable = construction.timetable
                        final_status = construction.status
                        reason_code = "OPTIMIZATION_INVALID_TIMETABLE_PRESERVED"
                        reason = (
                            "Simulated Annealing returned a timetable that "
                            "failed independent validation; the construction "
                            "timetable is preserved. "
                            f"{candidate_validation.violations[0].message}"
                        )
                else:
                    final_timetable = construction.timetable
                    final_status = construction.status
                    reason_code = "OPTIMIZATION_FAILED_TIMETABLE_PRESERVED"
                    reason = (
                        "Simulated Annealing did not complete successfully; the "
                        "construction timetable is preserved. "
                        f"{optimization_result.reason}"
                    )

        validation = validator.validate(final_timetable)
        if (
            final_status is SchedulingStatus.SCHEDULED
            and not validation.feasible
        ):
            final_status = SchedulingStatus.ERROR
            reason_code = "INDEPENDENT_VALIDATION_FAILED"
            reason = (
                "The generated timetable failed independent validation: "
                f"{validation.violations[0].message}"
            )
            final_timetable = final_timetable.model_copy(
                update={"status": final_status}
            )
            validation = validator.validate(final_timetable)

        execution_time = 0.0
        construction_nodes = 0
        construction_allocations = 0
        if construction.statistics is not None:
            execution_time += construction.statistics.elapsed_seconds
            construction_nodes = construction.statistics.search_nodes
            construction_allocations = construction.statistics.allocation_calls
        optimization_iterations = 0
        optimization_allocations = 0
        if optimization_result is not None:
            execution_time += optimization_result.statistics.elapsed_seconds
            optimization_iterations = optimization_result.statistics.iterations
            optimization_allocations = (
                optimization_result.statistics.allocation_calls
            )
        evaluation = evaluate_schedule(
            self.problem,
            final_timetable,
            algorithm=label,
            validation_report=validation,
            objective_config=objective_configuration,
            min_break_minutes=break_minutes,
            execution_time_seconds=execution_time,
            search_nodes=construction_nodes,
            iterations=optimization_iterations,
            allocation_calls=construction_allocations
            + optimization_allocations,
            initial_objective_total=(
                optimization_result.initial_objective.total
                if optimization_result is not None
                else None
            ),
            final_objective_total=(
                optimization_result.best_objective.total
                if optimization_result is not None
                and optimization_accepted
                else None
            ),
        )
        metadata = self.configuration.to_dict()
        metadata["effective_algorithm"] = label
        metadata["sharing_policy_name"] = policy.name
        metadata["sharing_policy_status"] = validation.policy_status
        return SchedulingRunResult(
            algorithm=label,
            status=final_status,
            timetable=final_timetable,
            construction_result=construction,
            optimization_result=optimization_result,
            validation_report=validation,
            evaluation=evaluation,
            configuration_metadata=metadata,
            reason=reason,
            reason_code=reason_code,
        )

    def run_first_fit(self, **kwargs) -> SchedulingRunResult:
        return self.run(algorithm="FIRST_FIT", optimize=False, **kwargs)

    def run_dsatur(self, optimize: bool = False, **kwargs) -> SchedulingRunResult:
        return self.run(algorithm="DSATUR", optimize=optimize, **kwargs)


def run_scheduling(
    problem: SchedulingProblem,
    configuration: EngineConfiguration | None = None,
    algorithm: str | None = None,
    **kwargs,
) -> SchedulingRunResult:
    return SchedulingService(problem, configuration).run(
        algorithm=algorithm,
        **kwargs,
    )
