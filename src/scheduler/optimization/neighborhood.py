from random import Random

from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.optimization.move_executor import MoveExecutor, MoveOutcome
from scheduler.optimization.move_generator import Move, MoveGenerator, MoveType
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.schedule_state import ScheduleState

__all__ = [
    "Move",
    "MoveExecutor",
    "MoveGenerator",
    "MoveOutcome",
    "MoveType",
    "Neighborhood",
    "apply_move",
    "propose_move",
]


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
        self.generator = MoveGenerator(problem)
        self.executor = MoveExecutor(checker, allocator)

    def propose(self, state: ScheduleState, rng: Random) -> Move | None:
        return self.generator.propose(state, rng)

    def apply(self, state: ScheduleState, move: Move) -> MoveOutcome:
        return self.executor.apply(state, move)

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
