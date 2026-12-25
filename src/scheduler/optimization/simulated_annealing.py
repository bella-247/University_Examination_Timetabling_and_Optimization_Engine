from dataclasses import dataclass
from math import isfinite
from random import Random
from time import perf_counter

from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.optimization.acceptance import accept_delta
from scheduler.optimization.neighborhood import Neighborhood
from scheduler.optimization.objective import (
    ObjectiveConfig,
    ObjectiveResult,
    evaluate_objective,
)
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.schedule_state import ScheduleState
from scheduler.validation.schedule_validator import (
    ScheduleValidator,
    ValidationReport,
)


@dataclass(frozen=True)
class SimulatedAnnealingConfig:
    initial_temperature: float = 100.0
    minimum_temperature: float = 0.1
    cooling_rate: float = 0.95
    iterations_per_temperature: int = 500
    max_iterations: int = 50_000
    seed: int = 0

    def __post_init__(self) -> None:
        if (
            not isfinite(self.initial_temperature)
            or self.initial_temperature <= 0
        ):
            raise ValueError(
                "initial_temperature must be finite and greater than zero."
            )
        if not isfinite(self.minimum_temperature) or self.minimum_temperature <= 0:
            raise ValueError(
                "minimum_temperature must be finite and greater than zero."
            )
        if self.minimum_temperature > self.initial_temperature:
            raise ValueError(
                "minimum_temperature must not exceed initial_temperature."
            )
        if (
            not isfinite(self.cooling_rate)
            or self.cooling_rate <= 0
            or self.cooling_rate >= 1
        ):
            raise ValueError("cooling_rate must be between 0 and 1 exclusive.")
        if self.iterations_per_temperature <= 0:
            raise ValueError(
                "iterations_per_temperature must be greater than zero."
            )
        if self.max_iterations <= 0:
            raise ValueError("max_iterations must be greater than zero.")


@dataclass(frozen=True)
class OptimizationHistoryEntry:
    iteration: int
    current_cost: float
    best_cost: float
    temperature: float
    accepted: bool
    rejected_infeasible: bool
    event: str
    move_type: str | None = None
    candidate_cost: float | None = None
    delta: float | None = None
    accepted_moves: int = 0
    rejected_infeasible_candidates: int = 0
    reason: str = ""


@dataclass(frozen=True)
class OptimizationStatistics:
    algorithm: str = "SIMULATED_ANNEALING"
    iterations: int = 0
    accepted_moves: int = 0
    rejected_cost_moves: int = 0
    rejected_infeasible_candidates: int = 0
    allocation_calls: int = 0
    move_counts: tuple[tuple[str, int], ...] = ()
    elapsed_seconds: float = 0.0


@dataclass(frozen=True)
class SimulatedAnnealingResult:
    status: SchedulingStatus
    initial_timetable: Timetable
    timetable: Timetable
    current_timetable: Timetable
    initial_objective: ObjectiveResult
    best_objective: ObjectiveResult
    current_objective: ObjectiveResult
    history: tuple[OptimizationHistoryEntry, ...] = ()
    statistics: OptimizationStatistics = OptimizationStatistics()
    reason: str = ""
    reason_code: str = ""
    termination_reason: str = ""
    validation_report: ValidationReport | None = None

    @property
    def ok(self) -> bool:
        return self.status is SchedulingStatus.SCHEDULED

    @property
    def initial_cost(self) -> float:
        return self.initial_objective.total

    @property
    def best_cost(self) -> float:
        return self.best_objective.total

    @property
    def final_cost(self) -> float:
        return self.current_objective.total

    @property
    def current_cost(self) -> float:
        return self.current_objective.total

    @property
    def improved(self) -> bool:
        return self.best_objective.total < self.initial_objective.total

    @property
    def best_timetable(self) -> Timetable:
        return self.timetable

    @property
    def final_timetable(self) -> Timetable:
        return self.current_timetable

    @property
    def optimized_timetable(self) -> Timetable:
        return self.timetable

    @property
    def iterations(self) -> int:
        return self.statistics.iterations

    @property
    def accepted_moves(self) -> int:
        return self.statistics.accepted_moves

    @property
    def rejected_infeasible_candidates(self) -> int:
        return self.statistics.rejected_infeasible_candidates


class SimulatedAnnealingOptimizer:
    def __init__(
        self,
        problem: SchedulingProblem,
        initial_timetable: Timetable | None = None,
        config: SimulatedAnnealingConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.initial_timetable = initial_timetable
        self.config = config or SimulatedAnnealingConfig()
        self.sharing_policy = sharing_policy
        self.objective_config = objective_config or ObjectiveConfig()
        self.min_break_minutes = min_break_minutes

    def _invalid_result(
        self,
        initial_timetable: Timetable,
        initial_objective: ObjectiveResult,
        report: ValidationReport | None,
        reason_code: str,
        reason: str,
    ) -> SimulatedAnnealingResult:
        return SimulatedAnnealingResult(
            status=SchedulingStatus.INVALID_INPUT,
            initial_timetable=initial_timetable,
            timetable=initial_timetable,
            current_timetable=initial_timetable,
            initial_objective=initial_objective,
            best_objective=initial_objective,
            current_objective=initial_objective,
            reason=reason,
            reason_code=reason_code,
            validation_report=report,
        )

    def optimize(
        self,
        initial_timetable: Timetable | None = None,
    ) -> SimulatedAnnealingResult:
        timetable = initial_timetable or self.initial_timetable
        if timetable is None:
            raise ValueError("An initial feasible timetable is required.")
        initial_objective = evaluate_objective(
            self.problem,
            timetable.assignments,
            timetable.allocations,
            self.objective_config,
        )
        if timetable.status is not SchedulingStatus.SCHEDULED:
            return self._invalid_result(
                timetable,
                initial_objective,
                None,
                "INITIAL_TIMETABLE_NOT_SCHEDULED",
                (
                    "Simulated Annealing requires an initial timetable with "
                    "status SCHEDULED."
                ),
            )
        validator = ScheduleValidator(
            self.problem,
            sharing_policy=self.sharing_policy,
            min_break_minutes=self.min_break_minutes,
        )
        initial_report = validator.validate(timetable)
        if not initial_report.feasible:
            if initial_report.has_unverified_policy:
                reason_code = "INITIAL_TIMETABLE_POLICY_UNVERIFIED"
                reason = (
                    "Simulated Annealing rejected the initial timetable because "
                    "room-sharing policy verification is unavailable: "
                    f"{initial_report.unverified_policy_violations[0].message}"
                )
            else:
                reason_code = "INVALID_INITIAL_TIMETABLE"
                reason = (
                    "Simulated Annealing requires an independently validated "
                    "feasible initial timetable; found "
                    f"{len(initial_report.violations)} violation(s): "
                    f"{initial_report.violations[0].message}"
                )
            return self._invalid_result(
                timetable,
                initial_objective,
                initial_report,
                reason_code,
                reason,
            )

        started = perf_counter()
        config = self.config
        rng = Random(config.seed)
        checker = FeasibilityChecker(
            self.problem,
            self.sharing_policy,
            self.min_break_minutes,
        )
        allocator = RoomAllocator(
            self.problem,
            self.sharing_policy,
            min_break_minutes=self.min_break_minutes,
        )
        neighborhood = Neighborhood(self.problem, checker, allocator)
        current_state = ScheduleState.from_timetable(
            self.problem,
            timetable,
            self.sharing_policy,
        )
        best_state = current_state.copy()
        current_cost = initial_objective.total
        best_cost = current_cost
        best_objective = initial_objective
        temperature = config.initial_temperature
        iteration = 0
        accepted_moves = 0
        rejected_cost_moves = 0
        rejected_infeasible = 0
        allocation_calls = 0
        move_counts: dict[str, int] = {}
        history: list[OptimizationHistoryEntry] = []

        while (
            iteration < config.max_iterations
            and temperature > config.minimum_temperature
        ):
            for _ in range(config.iterations_per_temperature):
                if iteration >= config.max_iterations:
                    break
                iteration += 1
                move = neighborhood.propose(current_state, rng)
                if move is None:
                    history.append(
                        OptimizationHistoryEntry(
                            iteration=iteration,
                            current_cost=current_cost,
                            best_cost=best_cost,
                            temperature=temperature,
                            accepted=False,
                            rejected_infeasible=False,
                            event="NO_MOVE",
                            accepted_moves=accepted_moves,
                            rejected_infeasible_candidates=rejected_infeasible,
                            reason="No applicable candidate move was available.",
                        )
                    )
                    continue
                move_key = move.move_type.value
                move_counts[move_key] = move_counts.get(move_key, 0) + 1
                outcome = neighborhood.apply(current_state, move)
                allocation_calls += outcome.allocation_calls
                if not outcome.feasible or outcome.state is None:
                    rejected_infeasible += 1
                    history.append(
                        OptimizationHistoryEntry(
                            iteration=iteration,
                            current_cost=current_cost,
                            best_cost=best_cost,
                            temperature=temperature,
                            accepted=False,
                            rejected_infeasible=True,
                            event="REJECTED_INFEASIBLE",
                            move_type=move_key,
                            accepted_moves=accepted_moves,
                            rejected_infeasible_candidates=rejected_infeasible,
                            reason=outcome.reason,
                        )
                    )
                    continue
                candidate_objective = evaluate_objective(
                    self.problem,
                    outcome.state.assignments,
                    outcome.state.allocations,
                    self.objective_config,
                )
                delta = candidate_objective.total - current_cost
                accepted = accept_delta(delta, temperature, rng)
                if accepted:
                    accepted_moves += 1
                    current_state = outcome.state
                    current_cost = candidate_objective.total
                    if candidate_objective.total < best_cost:
                        best_cost = candidate_objective.total
                        best_objective = candidate_objective
                        best_state = outcome.state.copy()
                    history.append(
                        OptimizationHistoryEntry(
                            iteration=iteration,
                            current_cost=current_cost,
                            best_cost=best_cost,
                            temperature=temperature,
                            accepted=True,
                            rejected_infeasible=False,
                            event="ACCEPTED",
                            move_type=move_key,
                            candidate_cost=candidate_objective.total,
                            delta=delta,
                            accepted_moves=accepted_moves,
                            rejected_infeasible_candidates=rejected_infeasible,
                        )
                    )
                else:
                    rejected_cost_moves += 1
                    history.append(
                        OptimizationHistoryEntry(
                            iteration=iteration,
                            current_cost=current_cost,
                            best_cost=best_cost,
                            temperature=temperature,
                            accepted=False,
                            rejected_infeasible=False,
                            event="REJECTED_COST",
                            move_type=move_key,
                            candidate_cost=candidate_objective.total,
                            delta=delta,
                            accepted_moves=accepted_moves,
                            rejected_infeasible_candidates=rejected_infeasible,
                        )
                    )
            temperature *= config.cooling_rate

        elapsed = perf_counter() - started
        if iteration >= config.max_iterations:
            termination_reason = "MAX_ITERATIONS_REACHED"
        else:
            termination_reason = "MINIMUM_TEMPERATURE_REACHED"
        current_objective = evaluate_objective(
            self.problem,
            current_state.assignments,
            current_state.allocations,
            self.objective_config,
        )
        best_timetable = best_state.to_timetable(
            status=SchedulingStatus.SCHEDULED
        )
        final_report = validator.validate(best_timetable)
        if not final_report.feasible:
            return SimulatedAnnealingResult(
                status=SchedulingStatus.ERROR,
                initial_timetable=timetable,
                timetable=timetable,
                current_timetable=current_state.to_timetable(
                    status=SchedulingStatus.SCHEDULED
                ),
                initial_objective=initial_objective,
                best_objective=best_objective,
                current_objective=current_objective,
                history=tuple(history),
                statistics=OptimizationStatistics(
                    iterations=iteration,
                    accepted_moves=accepted_moves,
                    rejected_cost_moves=rejected_cost_moves,
                    rejected_infeasible_candidates=rejected_infeasible,
                    allocation_calls=allocation_calls,
                    move_counts=tuple(sorted(move_counts.items())),
                    elapsed_seconds=elapsed,
                ),
                reason=(
                    "Simulated Annealing final independent validation failed; "
                    "the original feasible timetable is preserved: "
                    f"{final_report.violations[0].message}"
                ),
                reason_code="INTERNAL_VALIDATION_FAILURE",
                termination_reason=termination_reason,
                validation_report=final_report,
            )
        return SimulatedAnnealingResult(
            status=SchedulingStatus.SCHEDULED,
            initial_timetable=timetable,
            timetable=best_timetable,
            current_timetable=current_state.to_timetable(
                status=SchedulingStatus.SCHEDULED
            ),
            initial_objective=initial_objective,
            best_objective=best_objective,
            current_objective=current_objective,
            history=tuple(history),
            statistics=OptimizationStatistics(
                iterations=iteration,
                accepted_moves=accepted_moves,
                rejected_cost_moves=rejected_cost_moves,
                rejected_infeasible_candidates=rejected_infeasible,
                allocation_calls=allocation_calls,
                move_counts=tuple(sorted(move_counts.items())),
                elapsed_seconds=elapsed,
            ),
            termination_reason=termination_reason,
            validation_report=final_report,
        )

    solve = optimize


def run_simulated_annealing(
    problem: SchedulingProblem,
    initial_timetable: Timetable,
    config: SimulatedAnnealingConfig | None = None,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
) -> SimulatedAnnealingResult:
    return SimulatedAnnealingOptimizer(
        problem,
        initial_timetable=initial_timetable,
        config=config,
        sharing_policy=sharing_policy,
        objective_config=objective_config,
        min_break_minutes=min_break_minutes,
    ).optimize()


simulated_annealing = run_simulated_annealing
optimize_with_simulated_annealing = run_simulated_annealing
SAConfig = SimulatedAnnealingConfig
SAResult = SimulatedAnnealingResult
