from dataclasses import dataclass
from datetime import datetime
from math import floor
from typing import Protocol, Sequence

from scheduler.domain.enums import SharingDecision


@dataclass(frozen=True)
class CapacityPolicy:
    factor: float = 0.5

    def __post_init__(self) -> None:
        if not 0 < self.factor <= 1:
            raise ValueError("capacity_factor must be greater than 0 and at most 1.")

    def usable_capacity(self, physical_capacity: int) -> int:
        if physical_capacity <= 0:
            raise ValueError("physical_capacity must be positive.")
        return floor(physical_capacity * self.factor)


@dataclass(frozen=True)
class AllocationInterval:
    exam_id: str
    room_id: str
    student_ids: frozenset[str]
    start_at: datetime
    end_at: datetime

    @property
    def student_count(self) -> int:
        return len(self.student_ids)

    def overlaps(self, other: "AllocationInterval") -> bool:
        return self.start_at < other.end_at and other.start_at < self.end_at


@dataclass(frozen=True)
class RoomSharingResult:
    decision: SharingDecision
    reason: str
    policy_name: str

    @property
    def allowed(self) -> bool:
        return self.decision is SharingDecision.ALLOWED

    @property
    def unverifiable(self) -> bool:
        return self.decision is SharingDecision.UNVERIFIABLE


class RoomSharingPolicy(Protocol):
    @property
    def name(self) -> str:
        ...

    def evaluate(
        self,
        room_id: str,
        allocations: Sequence[AllocationInterval],
    ) -> RoomSharingResult:
        ...


@dataclass(frozen=True)
class UnconfiguredRoomSharingPolicy:
    reason: str = (
        "No university-approved room-sharing and separation policy is configured; "
        "different examinations may not share a room until a policy is verified."
    )

    @property
    def name(self) -> str:
        return "unconfigured"

    def evaluate(
        self,
        room_id: str,
        allocations: Sequence[AllocationInterval],
    ) -> RoomSharingResult:
        return RoomSharingResult(
            decision=SharingDecision.UNVERIFIABLE,
            reason=self.reason,
            policy_name=self.name,
        )


@dataclass(frozen=True)
class DenyAllRoomSharingPolicy:
    @property
    def name(self) -> str:
        return "explicit-deny-all"

    def evaluate(
        self,
        room_id: str,
        allocations: Sequence[AllocationInterval],
    ) -> RoomSharingResult:
        return RoomSharingResult(
            decision=SharingDecision.DENIED,
            reason="Configured room-sharing policy denies different examinations sharing a room.",
            policy_name=self.name,
        )


@dataclass(frozen=True)
class AllowAllRoomSharingPolicy:
    policy_name: str = "explicit-allow-all-sharing"

    @property
    def name(self) -> str:
        return self.policy_name

    def evaluate(
        self,
        room_id: str,
        allocations: Sequence[AllocationInterval],
    ) -> RoomSharingResult:
        return RoomSharingResult(
            decision=SharingDecision.ALLOWED,
            reason="Configured policy explicitly allows room sharing.",
            policy_name=self.name,
        )


@dataclass(frozen=True)
class AllowedPairsRoomSharingPolicy:
    allowed_pairs: frozenset[tuple[str, str]]
    policy_name: str = "explicit-allowed-pairs"

    def __post_init__(self) -> None:
        normalized: set[tuple[str, str]] = set()
        for pair in self.allowed_pairs:
            if len(pair) != 2:
                raise ValueError(
                    "Each allowed room-sharing pair must contain exactly two examination IDs."
                )
            first, second = pair
            if not first or not second or not first.strip() or not second.strip():
                raise ValueError(
                    "Examination IDs in allowed_pairs must be non-empty strings."
                )
            if first == second:
                raise ValueError(
                    f"Allowed room-sharing pair cannot reference the same examination twice: '{first}'."
                )
            a, b = sorted((first, second))
            normalized.add((a, b))
        object.__setattr__(self, "allowed_pairs", frozenset(normalized))

    @property
    def name(self) -> str:
        return self.policy_name

    def evaluate(
        self,
        room_id: str,
        allocations: Sequence[AllocationInterval],
    ) -> RoomSharingResult:
        checked: set[tuple[str, str]] = set()
        for index, first_allocation in enumerate(allocations):
            for second_allocation in allocations[index + 1:]:
                if first_allocation.exam_id == second_allocation.exam_id:
                    continue
                if not first_allocation.overlaps(second_allocation):
                    continue
                first, second = sorted(
                    (first_allocation.exam_id, second_allocation.exam_id)
                )
                pair = (first, second)
                if pair in checked:
                    continue
                checked.add(pair)
                if pair not in self.allowed_pairs:
                    return RoomSharingResult(
                        decision=SharingDecision.DENIED,
                        reason=(
                            f"Explicit room-sharing policy does not allow "
                            f"examinations '{first}' and '{second}' to share."
                        ),
                        policy_name=self.name,
                    )
        return RoomSharingResult(
            decision=SharingDecision.ALLOWED,
            reason="Explicit room-sharing policy allows all overlapping examination pairs.",
            policy_name=self.name,
        )


@dataclass(frozen=True)
class EnrollmentPolicy:
    @property
    def status(self) -> str:
        return "OFFICIAL_CROSS_COHORT_REJECTED"

    def allows(
        self,
        student_cohort: tuple[str, int],
        exam_cohort: tuple[str, int],
    ) -> bool:
        return student_cohort == exam_cohort
