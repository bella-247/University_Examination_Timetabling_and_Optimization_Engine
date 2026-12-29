from dataclasses import dataclass
from enum import Enum
from random import Random

from scheduler.allocation.room_allocator import AllocationStrategy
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


class MoveGenerator:
    def __init__(self, problem: SchedulingProblem) -> None:
        self.problem = problem
        index = problem.time_index
        self._timeslot_ids = (
            index.sorted_timeslot_ids()
            if index is not None
            else tuple(timeslot.id for timeslot in problem.dataset.timeslots)
        )

    def propose(self, state: ScheduleState, rng: Random) -> Move | None:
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
            pairs = [
                (first, second)
                for index, first in enumerate(exam_ids)
                for second in exam_ids[index + 1:]
                if state.assignments[first] != state.assignments[second]
            ]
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

