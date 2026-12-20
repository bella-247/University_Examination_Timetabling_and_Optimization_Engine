from dataclasses import dataclass
from enum import Enum

from scheduler.domain.timetable import RoomAllocation


class AllocationStatus(str, Enum):
    ALLOCATED = "ALLOCATED"
    NO_FEASIBLE_ALLOCATION = "NO_FEASIBLE_ALLOCATION"
    POLICY_UNVERIFIED = "POLICY_UNVERIFIED"


@dataclass(frozen=True)
class AllocationResult:
    status: AllocationStatus
    allocations: tuple[RoomAllocation, ...] = ()
    reason: str = ""
    policy_unverified: bool = False

    @property
    def ok(self) -> bool:
        return self.status is AllocationStatus.ALLOCATED
