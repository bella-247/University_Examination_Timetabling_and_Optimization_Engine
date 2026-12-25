from enum import Enum
from itertools import combinations
from typing import Mapping, Sequence

from scheduler.allocation.allocation_result import (
    AllocationResult,
    AllocationStatus,
)
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.constraints.room_constraints import (
    availability_covers,
    collect_room_views,
    peak_occupancy_in_window,
    usable_capacity_for_room,
)
from scheduler.domain.policies import (
    RoomSharingPolicy,
    UnconfiguredRoomSharingPolicy,
)
from scheduler.domain.timetable import RoomAllocation
from scheduler.preparation.problem_builder import SchedulingProblem


class AllocationStrategy(str, Enum):
    BEST_FIT = "BEST_FIT"
    SPREAD = "SPREAD"


class RoomAllocator:
    def __init__(
        self,
        problem: SchedulingProblem,
        sharing_policy: RoomSharingPolicy | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.sharing_policy = sharing_policy or UnconfiguredRoomSharingPolicy()
        self.min_break_minutes = min_break_minutes
        self.checker = FeasibilityChecker(
            problem,
            self.sharing_policy,
            min_break_minutes=min_break_minutes,
        )
        self._exams = {exam.id: exam for exam in problem.dataset.examinations}
        self._rooms = {room.id: room for room in problem.dataset.rooms}
        self._enrolled = problem.enrollment_index

    def _room_free_capacities(
        self,
        exam_id: str,
        timeslot_id: str,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
        excluded_room_ids: frozenset[str],
    ) -> tuple[dict[str, int], set[str]]:
        examination = self._exams[exam_id]
        interval = self.checker.examination_interval(exam_id, timeslot_id)
        if interval is None:
            return {}, set()
        existing_by_room = collect_room_views(
            self.problem,
            assignments,
            allocations,
            exclude_exam_id=exam_id,
        )
        free_capacities: dict[str, int] = {}
        for room_id in sorted(self._rooms):
            if room_id in excluded_room_ids:
                continue
            room = self._rooms[room_id]
            if not availability_covers(room, interval):
                continue
            capacity = usable_capacity_for_room(self.problem, room_id)
            if capacity <= 0:
                continue
            existing_views = existing_by_room.get(room_id, ())
            occupied = peak_occupancy_in_window(
                existing_views,
                interval.start_at,
                interval.end_at,
            )
            free = capacity - occupied
            if free > 0:
                free_capacities[room_id] = free
        return free_capacities, set()

    def _build_plan(
        self,
        total_students: int,
        free_capacities: dict[str, int],
        strategy: AllocationStrategy,
    ) -> dict[str, int] | None:
        remaining = total_students
        available = dict(free_capacities)
        plan: dict[str, int] = {}
        while remaining > 0:
            if not available:
                return None
            if strategy is AllocationStrategy.BEST_FIT:
                fitting = [
                    room_id
                    for room_id, free in available.items()
                    if free >= remaining
                ]
                if fitting:
                    chosen = min(
                        fitting,
                        key=lambda room_id: (available[room_id], room_id),
                    )
                else:
                    chosen = min(
                        available,
                        key=lambda room_id: (-available[room_id], room_id),
                    )
            else:
                chosen = min(
                    available,
                    key=lambda room_id: (available[room_id], room_id),
                )
            allocated = min(remaining, available[chosen])
            plan[chosen] = allocated
            remaining -= allocated
            del available[chosen]
        return plan

    def _allocate_students(
        self,
        student_ids: Sequence[str],
        plan: Mapping[str, int],
    ) -> tuple[RoomAllocation, ...]:
        allocations: list[RoomAllocation] = []
        cursor = 0
        for room_id in sorted(plan):
            count = plan[room_id]
            roster = tuple(student_ids[cursor:cursor + count])
            cursor += count
            allocations.append(
                RoomAllocation(room_id=room_id, student_ids=roster)
            )
        return tuple(allocations)

    def allocate_exam(
        self,
        exam_id: str,
        timeslot_id: str,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
        excluded_room_ids: frozenset[str] = frozenset(),
        strategy: AllocationStrategy = AllocationStrategy.BEST_FIT,
    ) -> AllocationResult:
        examination = self._exams.get(exam_id)
        if examination is None:
            return AllocationResult(
                status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                reason=f"Unknown examination '{exam_id}'.",
            )
        basic_violations = self.checker.check_slot_basics(
            exam_id,
            timeslot_id,
        )
        if basic_violations:
            return AllocationResult(
                status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                reason=basic_violations[0].message,
            )
        student_ids = sorted(
            self._enrolled.students_for_exam(exam_id)
        )
        if not student_ids:
            violations = self.checker.check_candidate_assignment(
                exam_id,
                timeslot_id,
                (),
                assignments,
                allocations,
            )
            if violations:
                return AllocationResult(
                    status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                    reason=violations[0].message,
                )
            return AllocationResult(
                status=AllocationStatus.ALLOCATED,
                allocations=(),
            )

        blocked = set(excluded_room_ids)
        policy_unverified = False
        last_policy_reason = ""
        last_reason = (
            f"No feasible room allocation exists for examination '{exam_id}' "
            f"in timeslot '{timeslot_id}'."
        )
        while True:
            free_capacities, _ = self._room_free_capacities(
                exam_id,
                timeslot_id,
                assignments,
                allocations,
                frozenset(blocked),
            )
            if sum(free_capacities.values()) < len(student_ids):
                if policy_unverified:
                    return AllocationResult(
                        status=AllocationStatus.POLICY_UNVERIFIED,
                        reason=last_policy_reason or last_reason,
                        policy_unverified=True,
                    )
                return AllocationResult(
                    status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                    reason=last_reason,
                )
            plan = self._build_plan(
                len(student_ids),
                free_capacities,
                strategy,
            )
            if plan is None:
                if policy_unverified:
                    return AllocationResult(
                        status=AllocationStatus.POLICY_UNVERIFIED,
                        reason=last_policy_reason or last_reason,
                        policy_unverified=True,
                    )
                return AllocationResult(
                    status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                    reason=last_reason,
                )
            candidate_allocations = self._allocate_students(
                student_ids,
                plan,
            )
            violations = self.checker.check_candidate_assignment(
                exam_id,
                timeslot_id,
                candidate_allocations,
                assignments,
                allocations,
            )
            if not violations:
                return AllocationResult(
                    status=AllocationStatus.ALLOCATED,
                    allocations=candidate_allocations,
                )
            policy_violations = [
                violation for violation in violations
                if violation.code == "H7"
            ]
            if policy_violations:
                progress = False
                for violation in policy_violations:
                    room_id = violation.entities[0] if violation.entities else ""
                    if room_id in self._rooms and room_id not in blocked:
                        blocked.add(room_id)
                        progress = True
                    if violation.unverified:
                        policy_unverified = True
                    last_policy_reason = violation.message
                if progress:
                    continue
                return AllocationResult(
                    status=(
                        AllocationStatus.POLICY_UNVERIFIED
                        if policy_unverified
                        else AllocationStatus.NO_FEASIBLE_ALLOCATION
                    ),
                    reason=last_policy_reason or violations[0].message,
                    policy_unverified=policy_unverified,
                )
            if policy_unverified:
                return AllocationResult(
                    status=AllocationStatus.POLICY_UNVERIFIED,
                    reason=last_policy_reason or violations[0].message,
                    policy_unverified=True,
                )
            return AllocationResult(
                status=AllocationStatus.NO_FEASIBLE_ALLOCATION,
                reason=violations[0].message,
            )

    def allocate_exam_alternatives(
        self,
        exam_id: str,
        timeslot_id: str,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
        excluded_room_ids: frozenset[str] = frozenset(),
        max_alternatives: int = 8,
    ) -> tuple[tuple[tuple[RoomAllocation, ...], ...], bool, bool, str]:
        if max_alternatives <= 0:
            raise ValueError("max_alternatives must be greater than zero.")
        examination = self._exams.get(exam_id)
        if examination is None:
            return (), False, False, ""
        if self.checker.check_slot_basics(exam_id, timeslot_id):
            return (), False, False, ""
        student_ids = sorted(self._enrolled.students_for_exam(exam_id))
        if not student_ids:
            violations = self.checker.check_candidate_assignment(
                exam_id,
                timeslot_id,
                (),
                assignments,
                allocations,
            )
            if violations:
                return (), False, False, ""
            return ((),), False, False, ""

        results: list[tuple[RoomAllocation, ...]] = []
        seen_keys: set[tuple[str, ...]] = set()
        policy_unverified = False
        policy_reason = ""
        truncated = False

        # Start with greedy BEST_FIT as the first candidate.
        greedy = self.allocate_exam(
            exam_id,
            timeslot_id,
            assignments,
            allocations,
            excluded_room_ids=excluded_room_ids,
            strategy=AllocationStrategy.BEST_FIT,
        )
        if greedy.status is AllocationStatus.POLICY_UNVERIFIED:
            policy_unverified = True
            policy_reason = greedy.reason
        elif greedy.ok:
            key = tuple(item.room_id for item in greedy.allocations)
            seen_keys.add(key)
            results.append(greedy.allocations)

        free_capacities, _ = self._room_free_capacities(
            exam_id,
            timeslot_id,
            assignments,
            allocations,
            excluded_room_ids,
        )
        total_students = len(student_ids)
        if sum(free_capacities.values()) < total_students:
            return tuple(results), False, policy_unverified, policy_reason

        room_ids = sorted(free_capacities)
        for size in range(1, len(room_ids) + 1):
            for combo in combinations(room_ids, size):
                if combo in seen_keys:
                    continue
                total_cap = sum(free_capacities[rid] for rid in combo)
                if total_cap < total_students:
                    continue
                # Pack students greedily in deterministic room order.
                remaining = total_students
                plan: dict[str, int] = {}
                for rid in combo:
                    take = min(remaining, free_capacities[rid])
                    if take > 0:
                        plan[rid] = take
                        remaining -= take
                    if remaining == 0:
                        break
                if remaining > 0 or len(plan) != len(combo):
                    continue
                candidate_allocs = self._allocate_students(student_ids, plan)
                violations = self.checker.check_candidate_assignment(
                    exam_id,
                    timeslot_id,
                    candidate_allocs,
                    assignments,
                    allocations,
                )
                if not violations:
                    if len(results) >= max_alternatives:
                        truncated = True
                        return (
                            tuple(results),
                            truncated,
                            policy_unverified,
                            policy_reason,
                        )
                    seen_keys.add(combo)
                    results.append(candidate_allocs)
                else:
                    for violation in violations:
                        if violation.code == "H7" and violation.unverified:
                            policy_unverified = True
                            policy_reason = violation.message
        return tuple(results), truncated, policy_unverified, policy_reason

    def allocate(
        self,
        exam_id: str,
        timeslot_id: str,
        assignments: Mapping[str, str],
        allocations: Mapping[str, Sequence[RoomAllocation]],
        excluded_room_ids: frozenset[str] = frozenset(),
        strategy: AllocationStrategy = AllocationStrategy.BEST_FIT,
    ) -> AllocationResult:
        return self.allocate_exam(
            exam_id,
            timeslot_id,
            assignments,
            allocations,
            excluded_room_ids=excluded_room_ids,
            strategy=strategy,
        )


def allocate_exam_rooms(
    problem: SchedulingProblem,
    exam_id: str,
    timeslot_id: str,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]],
    sharing_policy: RoomSharingPolicy | None = None,
    excluded_room_ids: frozenset[str] = frozenset(),
    strategy: AllocationStrategy = AllocationStrategy.BEST_FIT,
) -> AllocationResult:
    allocator = RoomAllocator(problem, sharing_policy)
    return allocator.allocate_exam(
        exam_id,
        timeslot_id,
        assignments,
        allocations,
        excluded_room_ids=excluded_room_ids,
        strategy=strategy,
    )
