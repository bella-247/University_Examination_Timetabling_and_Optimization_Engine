from typing import Mapping, Sequence

from scheduler.domain.timetable import RoomAllocation


class AllocationState:
    def __init__(
        self,
        allocations: Mapping[str, Sequence[RoomAllocation]] | None = None,
    ) -> None:
        self._allocations: dict[str, tuple[RoomAllocation, ...]] = {
            exam_id: tuple(items)
            for exam_id, items in (allocations or {}).items()
        }

    def snapshot(self) -> dict[str, tuple[RoomAllocation, ...]]:
        return dict(self._allocations)

    def restore(self, snapshot: Mapping[str, Sequence[RoomAllocation]]) -> None:
        self._allocations = {
            exam_id: tuple(items)
            for exam_id, items in snapshot.items()
        }

    def allocations_for(self, exam_id: str) -> tuple[RoomAllocation, ...]:
        return self._allocations.get(exam_id, ())

    def set_for_exam(
        self,
        exam_id: str,
        allocations: Sequence[RoomAllocation],
    ) -> None:
        self._allocations[exam_id] = tuple(allocations)

    def remove_exam(self, exam_id: str) -> tuple[RoomAllocation, ...]:
        return self._allocations.pop(exam_id, ())

    def as_mapping(self) -> dict[str, tuple[RoomAllocation, ...]]:
        return dict(self._allocations)

    def copy(self) -> "AllocationState":
        return AllocationState(self._allocations)
