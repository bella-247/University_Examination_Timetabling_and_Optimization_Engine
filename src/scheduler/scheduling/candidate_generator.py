from dataclasses import dataclass
from typing import Sequence

from scheduler.allocation.room_allocator import (
    AllocationStrategy,
    RoomAllocator,
)
from scheduler.allocation.allocation_result import AllocationStatus
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.constraints.room_constraints import usable_capacity_for_room
from scheduler.constraints.temporal_constraints import (
    find_candidate_temporal_violations,
)
from scheduler.domain.timetable import RoomAllocation
from scheduler.optimization.objective import ObjectiveConfig, evaluate_objective
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.schedule_state import ScheduleState


@dataclass(frozen=True)
class AssignmentCandidate:
    exam_id: str
    timeslot_id: str
    allocations: tuple[RoomAllocation, ...]
    incremental_cost: float | None = None


class CandidateGenerator:
    def __init__(
        self,
        problem: SchedulingProblem,
        checker: FeasibilityChecker,
        allocator: RoomAllocator,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.checker = checker
        self.allocator = allocator
        self.objective_config = objective_config or ObjectiveConfig()
        self.min_break_minutes = min_break_minutes
        self.allocation_calls = 0
        self.evaluated_timeslots = 0
        self.last_policy_unverified = False
        self.last_policy_reason = ""
        self._ordered_timeslots = (
            problem.time_index.sorted_timeslot_ids()
            if problem.time_index is not None
            else ()
        )

    def _capacity_fit(self, candidate: AssignmentCandidate) -> tuple[int, int]:
        fragmentation = len(candidate.allocations)
        waste = 0
        for allocation in candidate.allocations:
            capacity = usable_capacity_for_room(
                self.problem,
                allocation.room_id,
            )
            waste += max(0, capacity - allocation.student_count)
        return fragmentation, waste

    def generate_candidates(
        self,
        exam_id: str,
        state: ScheduleState,
        order_by_objective: bool = True,
        strategy: AllocationStrategy = AllocationStrategy.BEST_FIT,
        excluded_room_ids: frozenset[str] = frozenset(),
    ) -> tuple[AssignmentCandidate, ...]:
        self.last_policy_unverified = False
        self.last_policy_reason = ""
        candidates: list[AssignmentCandidate] = []
        for timeslot_id in self._ordered_timeslots:
            self.evaluated_timeslots += 1
            basic = self.checker.check_slot_basics(exam_id, timeslot_id)
            if basic:
                continue
            temporal = find_candidate_temporal_violations(
                self.problem,
                exam_id,
                timeslot_id,
                state.assignments,
                self.min_break_minutes,
            )
            if temporal:
                continue
            self.allocation_calls += 1
            allocation_result = self.allocator.allocate_exam(
                exam_id,
                timeslot_id,
                state.assignments,
                state.allocations,
                excluded_room_ids=excluded_room_ids,
                strategy=strategy,
            )
            if allocation_result.status is AllocationStatus.POLICY_UNVERIFIED:
                self.last_policy_unverified = True
                self.last_policy_reason = allocation_result.reason
                continue
            if not allocation_result.ok:
                continue
            candidate = AssignmentCandidate(
                exam_id=exam_id,
                timeslot_id=timeslot_id,
                allocations=allocation_result.allocations,
            )
            if order_by_objective:
                merged_assignments = dict(state.assignments)
                merged_assignments[exam_id] = timeslot_id
                merged_allocations = dict(state.allocations)
                merged_allocations[exam_id] = allocation_result.allocations
                result = evaluate_objective(
                    self.problem,
                    merged_assignments,
                    merged_allocations,
                    self.objective_config,
                )
                candidate = AssignmentCandidate(
                    exam_id=exam_id,
                    timeslot_id=timeslot_id,
                    allocations=allocation_result.allocations,
                    incremental_cost=result.total,
                )
            candidates.append(candidate)

        if order_by_objective:
            def sort_key(candidate: AssignmentCandidate):
                fragmentation, waste = self._capacity_fit(candidate)
                interval = (
                    self.problem.time_index.interval_for_timeslot(
                        candidate.timeslot_id
                    )
                    if self.problem.time_index is not None
                    else None
                )
                return (
                    candidate.incremental_cost
                    if candidate.incremental_cost is not None
                    else 0.0,
                    fragmentation,
                    waste,
                    interval.start_at if interval is not None else None,
                    candidate.timeslot_id,
                    tuple(item.room_id for item in candidate.allocations),
                )
            candidates.sort(key=sort_key)
        else:
            def chronological_key(candidate: AssignmentCandidate):
                interval = (
                    self.problem.time_index.interval_for_timeslot(
                        candidate.timeslot_id
                    )
                    if self.problem.time_index is not None
                    else None
                )
                return (
                    interval.start_at if interval is not None else None,
                    candidate.timeslot_id,
                    tuple(item.room_id for item in candidate.allocations),
                )
            candidates.sort(key=chronological_key)
        return tuple(candidates)
