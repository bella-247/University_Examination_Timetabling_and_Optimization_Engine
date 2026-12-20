from dataclasses import dataclass
from enum import Enum
from random import Random

from scheduler.allocation.allocation_result import AllocationResult, AllocationStatus
from scheduler.allocation.room_allocator import AllocationStrategy, RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.schedule_state import ScheduleState


class MoveType(str, Enum):
    TIMESLOT_CHANGE = "TIMESLOT_CHANGE"
    ROOM_REALLOCATION = "ROOM_REALLOCATION"
    ROOM_COMBINATION_CHANGE = "ROOM_COMBINATION_CHANGE"
    TIMESLOT_SWAP = "TIMESLOT_SWAP"


@dataclass(frozen=True)
class Move:
    move_type: MoveType
    exam_id: str
    target_timeslot_id: str | None = None
    second_exam_id: str | None = None
    second_target_timeslot_id: str | None = None
    strategy: AllocationStrategy | None = None
    excluded_room_ids: frozenset[str] = frozenset()


@dataclass(frozen=True)
class MoveOutcome:
    feasible: bool
    move: Move | None = None
    state: ScheduleState | None = None
    reason: str = ""
    policy_unverified: bool = False
    allocation_calls: int = 0


class Neighborhood:
    def __init__(
        self,
        problem: SchedulingProblem,
        checker: FeasibilityChecker,
        allocator: RoomAllocator,
    ) -> None:
        self.problem = problem
        self.checker = checker
        self.allocator = allocator
        index = problem.time_index
        self._timeslot_ids = (
            index.sorted_timeslot_ids()
            if index is not None
            else tuple(timeslot.id for timeslot in problem.dataset.timeslots)
        )

    def propose(
        self,
        state: ScheduleState,
        rng: Random,
    ) -> Move | None:
        exam_ids = sorted(
            examination.id
            for examination in self.problem.dataset.examinations
            if examination.id in state.assignments
        )
        if not exam_ids:
            return None
        move_types = [
            MoveType.TIMESLOT_CHANGE,
            MoveType.ROOM_REALLOCATION,
            MoveType.ROOM_COMBINATION_CHANGE,
        ]
        if len(exam_ids) >= 2:
            move_types.append(MoveType.TIMESLOT_SWAP)
        move_type = rng.choice(move_types)
        if move_type is MoveType.TIMESLOT_SWAP:
            pairs = []
            for index, first in enumerate(exam_ids):
                for second in exam_ids[index + 1:]:
                    if state.assignments[first] != state.assignments[second]:
                        pairs.append((first, second))
            if not pairs:
                return None
            first, second = rng.choice(pairs)
            return Move(
                move_type=MoveType.TIMESLOT_SWAP,
                exam_id=first,
                target_timeslot_id=state.assignments[second],
                second_exam_id=second,
                second_target_timeslot_id=state.assignments[first],
                strategy=rng.choice(
                    [AllocationStrategy.BEST_FIT, AllocationStrategy.SPREAD]
                ),
            )
        exam_id = rng.choice(exam_ids)
        current_timeslot = state.assignments[exam_id]
        strategy = rng.choice(
            [AllocationStrategy.BEST_FIT, AllocationStrategy.SPREAD]
        )
        if move_type is MoveType.TIMESLOT_CHANGE:
            targets = [
                timeslot_id
                for timeslot_id in self._timeslot_ids
                if timeslot_id != current_timeslot
            ]
            if not targets:
                return None
            return Move(
                move_type=MoveType.TIMESLOT_CHANGE,
                exam_id=exam_id,
                target_timeslot_id=rng.choice(targets),
                strategy=strategy,
            )
        excluded: frozenset[str] = frozenset()
        if move_type is MoveType.ROOM_COMBINATION_CHANGE:
            current_rooms = sorted(
                {
                    allocation.room_id
                    for allocation in state.allocations.get(exam_id, ())
                }
            )
            if current_rooms:
                excluded = frozenset({rng.choice(current_rooms)})
        return Move(
            move_type=move_type,
            exam_id=exam_id,
            target_timeslot_id=current_timeslot,
            strategy=strategy,
            excluded_room_ids=excluded,
        )

    def _reject(
        self,
        move: Move,
        reason: str,
        allocation_calls: int = 0,
        policy_unverified: bool = False,
    ) -> MoveOutcome:
        return MoveOutcome(
            feasible=False,
            move=move,
            state=None,
            reason=reason,
            policy_unverified=policy_unverified,
            allocation_calls=allocation_calls,
        )

    def _finalize(
        self,
        move: Move,
        working: ScheduleState,
        allocation_calls: int,
    ) -> MoveOutcome:
        violations = self.checker.check_schedule(
            working.assignments,
            working.allocations,
        )
        if violations:
            return self._reject(
                move,
                reason=violations[0].message,
                allocation_calls=allocation_calls,
                policy_unverified=any(
                    violation.unverified for violation in violations
                ),
            )
        return MoveOutcome(
            feasible=True,
            move=move,
            state=working,
            allocation_calls=allocation_calls,
        )

    def _evaluate_allocation(
        self,
        move: Move,
        exam_id: str,
        timeslot_id: str,
        working: ScheduleState,
        excluded_room_ids: frozenset[str],
    ) -> tuple[AllocationResult, int]:
        result = self.allocator.allocate_exam(
            exam_id,
            timeslot_id,
            working.assignments,
            working.allocations,
            excluded_room_ids=excluded_room_ids,
            strategy=move.strategy or AllocationStrategy.BEST_FIT,
        )
        return result, 1

    def _apply_single_exam(
        self,
        state: ScheduleState,
        move: Move,
    ) -> MoveOutcome:
        if (
            move.exam_id not in state.assignments
            or move.target_timeslot_id is None
        ):
            return self._reject(move, "Move references an unassigned examination.")
        working = state.copy()
        working.undo_assignment(move.exam_id)
        result, calls = self._evaluate_allocation(
            move,
            move.exam_id,
            move.target_timeslot_id,
            working,
            move.excluded_room_ids,
        )
        if result.status is AllocationStatus.POLICY_UNVERIFIED:
            return self._reject(
                move,
                result.reason or "Room-sharing policy is unverified.",
                allocation_calls=calls,
                policy_unverified=True,
            )
        if not result.ok:
            return self._reject(
                move,
                result.reason or "No feasible room allocation exists.",
                allocation_calls=calls,
            )
        working.apply_assignment(
            move.exam_id,
            move.target_timeslot_id,
            result.allocations,
        )
        return self._finalize(move, working, calls)

    def _apply_swap(
        self,
        state: ScheduleState,
        move: Move,
    ) -> MoveOutcome:
        if (
            move.second_exam_id is None
            or move.target_timeslot_id is None
            or move.second_target_timeslot_id is None
            or move.exam_id not in state.assignments
            or move.second_exam_id not in state.assignments
            or move.exam_id == move.second_exam_id
        ):
            return self._reject(move, "Swap references invalid examinations.")
        working = state.copy()
        working.undo_assignment(move.exam_id)
        working.undo_assignment(move.second_exam_id)
        first_result, first_calls = self._evaluate_allocation(
            move,
            move.exam_id,
            move.target_timeslot_id,
            working,
            frozenset(),
        )
        if first_result.status is AllocationStatus.POLICY_UNVERIFIED:
            return self._reject(
                move,
                first_result.reason or "Room-sharing policy is unverified.",
                allocation_calls=first_calls,
                policy_unverified=True,
            )
        if not first_result.ok:
            return self._reject(
                move,
                first_result.reason or "No feasible room allocation exists.",
                allocation_calls=first_calls,
            )
        working.apply_assignment(
            move.exam_id,
            move.target_timeslot_id,
            first_result.allocations,
        )
        second_result, second_calls = self._evaluate_allocation(
            move,
            move.second_exam_id,
            move.second_target_timeslot_id,
            working,
            frozenset(),
        )
        calls = first_calls + second_calls
        if second_result.status is AllocationStatus.POLICY_UNVERIFIED:
            return self._reject(
                move,
                second_result.reason or "Room-sharing policy is unverified.",
                allocation_calls=calls,
                policy_unverified=True,
            )
        if not second_result.ok:
            return self._reject(
                move,
                second_result.reason or "No feasible room allocation exists.",
                allocation_calls=calls,
            )
        working.apply_assignment(
            move.second_exam_id,
            move.second_target_timeslot_id,
            second_result.allocations,
        )
        return self._finalize(move, working, calls)

    def apply(self, state: ScheduleState, move: Move) -> MoveOutcome:
        if move.move_type is MoveType.TIMESLOT_SWAP:
            return self._apply_swap(state, move)
        return self._apply_single_exam(state, move)

    def run(self, state: ScheduleState, rng: Random) -> MoveOutcome | None:
        move = self.propose(state, rng)
        if move is None:
            return None
        return self.apply(state, move)


def propose_move(
    problem: SchedulingProblem,
    checker: FeasibilityChecker,
    allocator: RoomAllocator,
    state: ScheduleState,
    rng: Random,
) -> Move | None:
    return Neighborhood(problem, checker, allocator).propose(state, rng)


def apply_move(
    problem: SchedulingProblem,
    checker: FeasibilityChecker,
    allocator: RoomAllocator,
    state: ScheduleState,
    move: Move,
) -> MoveOutcome:
    return Neighborhood(problem, checker, allocator).apply(state, move)
