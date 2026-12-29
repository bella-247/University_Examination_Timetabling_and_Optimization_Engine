from random import Random
from time import perf_counter
from typing import Protocol

from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.optimization.neighborhood import Neighborhood
from scheduler.optimization.objective import (
    ObjectiveConfig,
    ObjectiveResult,
    evaluate_objective,
)
from scheduler.optimization.result import (
    OptimizationHistoryEntry,
    OptimizationResult,
)
from scheduler.optimization.statistics import OptimizationStatistics
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.schedule_state import ScheduleState
from scheduler.validation.schedule_validator import (
    ScheduleValidator,
    ValidationReport,
)


class AcceptancePolicy(Protocol):
    @property
    def algorithm_name(self) -> str:
        ...

    def initialize(self, initial_cost: float) -> None:
        ...

    def current_parameter(self) -> float:
        ...

    def should_stop(self, iteration: int) -> bool:
        ...

    def accept(
        self,
        delta: float,
        current_cost: float,
        candidate_cost: float,
        rng: Random,
    ) -> bool:
        ...

    def after_iteration(self, iteration: int) -> None:
        ...

    def termination_reason(self, iteration: int) -> str:
        ...


def _invalid_result(
    initial_timetable: Timetable,
    initial_objective: ObjectiveResult,
    report: ValidationReport | None,
    reason_code: str,
    reason: str,
    algorithm_name: str,
) -> OptimizationResult:
    return OptimizationResult(
        status=SchedulingStatus.INVALID_INPUT,
        initial_timetable=initial_timetable,
        timetable=initial_timetable,
        current_timetable=initial_timetable,
        initial_objective=initial_objective,
        best_objective=initial_objective,
        current_objective=initial_objective,
        statistics=OptimizationStatistics(algorithm=algorithm_name),
        reason=reason,
        reason_code=reason_code,
        validation_report=report,
    )


def run_local_search(
    problem: SchedulingProblem,
    timetable: Timetable,
    policy: AcceptancePolicy,
    *,
    max_iterations: int,
    seed: int,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
) -> OptimizationResult:
    obj_config = objective_config or ObjectiveConfig()
    initial_objective = evaluate_objective(
        problem,
        timetable.assignments,
        timetable.allocations,
        obj_config,
    )
    if timetable.status is not SchedulingStatus.SCHEDULED:
        return _invalid_result(
            timetable,
            initial_objective,
            None,
            "INITIAL_TIMETABLE_NOT_SCHEDULED",
            (
                f"{policy.algorithm_name} requires an initial timetable with "
                "status SCHEDULED."
            ),
            policy.algorithm_name,
        )
    validator = ScheduleValidator(
        problem,
        sharing_policy=sharing_policy,
        min_break_minutes=min_break_minutes,
    )
    initial_report = validator.validate(timetable)
    if not initial_report.feasible:
        if initial_report.has_unverified_policy:
            reason_code = "INITIAL_TIMETABLE_POLICY_UNVERIFIED"
            reason = (
                f"{policy.algorithm_name} rejected the initial timetable because "
                "room-sharing policy verification is unavailable: "
                f"{initial_report.unverified_policy_violations[0].message}"
            )
        else:
            reason_code = "INVALID_INITIAL_TIMETABLE"
            reason = (
                f"{policy.algorithm_name} requires an independently validated "
                "feasible initial timetable; found "
                f"{len(initial_report.violations)} violation(s): "
                f"{initial_report.violations[0].message}"
            )
        return _invalid_result(
            timetable,
            initial_objective,
            initial_report,
            reason_code,
            reason,
            policy.algorithm_name,
        )

    started = perf_counter()
    rng = Random(seed)
    checker = FeasibilityChecker(
        problem,
        sharing_policy,
        min_break_minutes,
    )
    allocator = RoomAllocator(
        problem,
        sharing_policy,
        min_break_minutes=min_break_minutes,
    )
    neighborhood = Neighborhood(problem, checker, allocator)
    current_state = ScheduleState.from_timetable(
        problem,
        timetable,
        sharing_policy,
    )
    best_state = current_state.copy()
    current_cost = initial_objective.total
    best_cost = current_cost
    best_objective = initial_objective
    policy.initialize(initial_objective.total)

    iteration = 0
    accepted_moves = 0
    rejected_cost_moves = 0
    rejected_infeasible = 0
    allocation_calls = 0
    move_counts: dict[str, int] = {}
    history: list[OptimizationHistoryEntry] = []

    while iteration < max_iterations and not policy.should_stop(iteration):
        iteration += 1
        param = policy.current_parameter()
        move = neighborhood.propose(current_state, rng)
        if move is None:
            history.append(
                OptimizationHistoryEntry(
                    iteration=iteration,
                    current_cost=current_cost,
                    best_cost=best_cost,
                    temperature=param,
                    accepted=False,
                    rejected_infeasible=False,
                    event="NO_MOVE",
                    accepted_moves=accepted_moves,
                    rejected_infeasible_candidates=rejected_infeasible,
                    reason="No applicable candidate move was available.",
                )
            )
            policy.after_iteration(iteration)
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
                    temperature=param,
                    accepted=False,
                    rejected_infeasible=True,
                    event="REJECTED_INFEASIBLE",
                    move_type=move_key,
                    accepted_moves=accepted_moves,
                    rejected_infeasible_candidates=rejected_infeasible,
                    reason=outcome.reason,
                )
            )
            policy.after_iteration(iteration)
            continue
        candidate_objective = evaluate_objective(
            problem,
            outcome.state.assignments,
            outcome.state.allocations,
            obj_config,
        )
        delta = candidate_objective.total - current_cost
        accepted = policy.accept(
            delta,
            current_cost,
            candidate_objective.total,
            rng,
        )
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
                    temperature=param,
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
                    temperature=param,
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
        policy.after_iteration(iteration)

    elapsed = perf_counter() - started
    termination_reason = policy.termination_reason(iteration)
    current_objective = evaluate_objective(
        problem,
        current_state.assignments,
        current_state.allocations,
        obj_config,
    )
    best_timetable = best_state.to_timetable(status=SchedulingStatus.SCHEDULED)
    final_report = validator.validate(best_timetable)
    stats = OptimizationStatistics(
        algorithm=policy.algorithm_name,
        iterations=iteration,
        accepted_moves=accepted_moves,
        rejected_cost_moves=rejected_cost_moves,
        rejected_infeasible_candidates=rejected_infeasible,
        allocation_calls=allocation_calls,
        move_counts=tuple(sorted(move_counts.items())),
        elapsed_seconds=elapsed,
    )
    if not final_report.feasible:
        failure_detail = (
            final_report.violations[0].message
            if final_report.violations
            else "Validation reported an infeasible timetable without violation details."
        )
        return OptimizationResult(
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
            statistics=stats,
            reason=(
                f"{policy.algorithm_name} final independent validation failed; "
                f"the original feasible timetable is preserved: {failure_detail}"
            ),
            reason_code="INTERNAL_VALIDATION_FAILURE",
            termination_reason=termination_reason,
            validation_report=final_report,
        )
    return OptimizationResult(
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
        statistics=stats,
        termination_reason=termination_reason,
        validation_report=final_report,
    )

