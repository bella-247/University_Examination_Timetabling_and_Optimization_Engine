from collections import defaultdict
from datetime import datetime
from typing import Mapping, Sequence

from scheduler.domain.models import DateTimeInterval, Room
from scheduler.domain.policies import (
    AllocationInterval,
    CapacityPolicy,
    RoomSharingPolicy,
    RoomSharingResult,
    UnconfiguredRoomSharingPolicy,
)
from scheduler.domain.timetable import RoomAllocation
from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


def usable_capacity_for_room(
    problem: SchedulingProblem,
    room_id: str,
) -> int:
    room = {item.id: item for item in problem.dataset.rooms}.get(room_id)
    if room is None:
        return 0
    policy = CapacityPolicy(problem.room_requirements.capacity_factor)
    return policy.usable_capacity(room.physical_capacity)


def availability_covers(room: Room, interval: DateTimeInterval) -> bool:
    if room.available_intervals is None:
        return True
    if not room.available_intervals:
        return False
    try:
        cursor = interval.start_at
        for available in sorted(
            room.available_intervals,
            key=lambda item: (item.start_at, item.end_at),
        ):
            if available.end_at <= cursor:
                continue
            if available.start_at > cursor:
                return False
            if available.end_at > cursor:
                cursor = available.end_at
            if cursor >= interval.end_at:
                return True
        return cursor >= interval.end_at
    except TypeError as error:
        raise ValueError(
            "Room availability and examination interval must use consistent "
            "timezone awareness."
        ) from error


def check_room_availability(
    problem: SchedulingProblem,
    room_id: str,
    timeslot_id: str,
    duration_minutes: int,
    exam_id: str = "",
    existing_allocations: Sequence[RoomAllocation] = (),
) -> ConstraintViolation | None:
    rooms = {room.id: room for room in problem.dataset.rooms}
    room = rooms.get(room_id)
    if room is None:
        return ConstraintViolation(
            code="H13",
            message=f"Allocation references unknown room '{room_id}'.",
            entities=(exam_id, room_id),
        )
    index = problem.time_index
    if index is None:
        return ConstraintViolation(
            code="H13",
            message="Time index is unavailable.",
            entities=(exam_id, timeslot_id),
        )
    interval = index.examination_interval(timeslot_id, duration_minutes)
    if interval is None:
        return ConstraintViolation(
            code="H13",
            message=f"Allocation references unknown timeslot '{timeslot_id}'.",
            entities=(exam_id, timeslot_id, room_id),
        )
    if not availability_covers(room, interval):
        return ConstraintViolation(
            code="H8",
            message=(
                f"Room '{room_id}' is not available for the complete "
                f"examination interval of '{exam_id}' in timeslot "
                f"'{timeslot_id}'."
            ),
            entities=(exam_id, timeslot_id, room_id),
        )
    return None


def allocation_views(
    problem: SchedulingProblem,
    exam_id: str,
    timeslot_id: str,
    allocations: Sequence[RoomAllocation],
) -> tuple[AllocationInterval, ...]:
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    examination = examinations.get(exam_id)
    index = problem.time_index
    if examination is None or index is None:
        return ()
    interval = index.examination_interval(
        timeslot_id,
        examination.duration_minutes,
    )
    if interval is None:
        return ()
    return tuple(
        AllocationInterval(
            exam_id=exam_id,
            room_id=allocation.room_id,
            student_ids=frozenset(allocation.student_ids),
            start_at=interval.start_at,
            end_at=interval.end_at,
        )
        for allocation in allocations
        if allocation.student_ids
    )


def collect_room_views(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]],
    exclude_exam_id: str | None = None,
) -> dict[str, tuple[AllocationInterval, ...]]:
    grouped: dict[str, list[AllocationInterval]] = defaultdict(list)
    for exam_id in sorted(assignments):
        if exam_id == exclude_exam_id:
            continue
        if exam_id not in allocations:
            continue
        for view in allocation_views(
            problem,
            exam_id,
            assignments[exam_id],
            allocations[exam_id],
        ):
            grouped[view.room_id].append(view)
    return {
        room_id: tuple(views)
        for room_id, views in grouped.items()
    }


def peak_occupancy(
    views: Sequence[AllocationInterval],
) -> tuple[int, datetime | None]:
    events: dict[datetime, int] = defaultdict(int)
    for view in views:
        count = view.student_count
        if count <= 0:
            continue
        events[view.start_at] += count
        events[view.end_at] -= count
    current = 0
    peak = 0
    peak_at: datetime | None = None
    for timestamp in sorted(events):
        current += events[timestamp]
        if current > peak:
            peak = current
            peak_at = timestamp
    return peak, peak_at


def peak_occupancy_in_window(
    views: Sequence[AllocationInterval],
    start_at: datetime,
    end_at: datetime,
) -> int:
    clipped: list[AllocationInterval] = []
    for view in views:
        if view.start_at >= end_at or view.end_at <= start_at:
            continue
        clipped.append(
            AllocationInterval(
                exam_id=view.exam_id,
                room_id=view.room_id,
                student_ids=view.student_ids,
                start_at=max(view.start_at, start_at),
                end_at=min(view.end_at, end_at),
            )
        )
    peak, _ = peak_occupancy(clipped)
    return peak


def evaluate_room_sharing(
    room_id: str,
    existing_views: Sequence[AllocationInterval],
    candidate_view: AllocationInterval,
    sharing_policy: RoomSharingPolicy | None,
) -> RoomSharingResult | None:
    overlapping = tuple(
        sorted(
            (
                view
                for view in existing_views
                if view.exam_id != candidate_view.exam_id
                and view.overlaps(candidate_view)
            ),
            key=lambda view: (view.exam_id, view.start_at, view.end_at),
        )
    )
    if not overlapping:
        return None
    policy = sharing_policy or UnconfiguredRoomSharingPolicy()
    return policy.evaluate(room_id, (*overlapping, candidate_view))


def sharing_policy_components(
    views: Sequence[AllocationInterval],
) -> tuple[tuple[AllocationInterval, ...], ...]:
    """
    Group room views into connected overlapping-examination components.

    Time Complexity: O(v^2) worst case
    Space Complexity: O(v) auxiliary

    Where v is the number of room views.
    """
    if not views:
        return ()
    exam_ids = sorted({view.exam_id for view in views})
    if len(exam_ids) < 2:
        return ()
    parent = {exam_id: exam_id for exam_id in exam_ids}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(first: str, second: str) -> None:
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parent[second_root] = first_root

    has_overlap = False
    for index, first in enumerate(views):
        for second in views[index + 1:]:
            if first.exam_id != second.exam_id and first.overlaps(second):
                has_overlap = True
                union(first.exam_id, second.exam_id)
    if not has_overlap:
        return ()

    components: dict[str, list[AllocationInterval]] = defaultdict(list)
    for view in views:
        components[find(view.exam_id)].append(view)

    result: list[tuple[AllocationInterval, ...]] = []
    for root in sorted(components):
        component_views = tuple(
            sorted(
                components[root],
                key=lambda view: (
                    view.exam_id,
                    view.start_at,
                    view.end_at,
                ),
            )
        )
        if len({view.exam_id for view in component_views}) < 2:
            continue
        result.append(component_views)
    return tuple(result)


def sharing_violations_from_views(
    room_id: str,
    views: Sequence[AllocationInterval],
    sharing_policy: RoomSharingPolicy | None,
) -> tuple[ConstraintViolation, ...]:
    policy = sharing_policy or UnconfiguredRoomSharingPolicy()
    violations: list[ConstraintViolation] = []
    for component_views in sharing_policy_components(views):
        component_exams = {view.exam_id for view in component_views}
        result = policy.evaluate(room_id, component_views)
        if result.allowed:
            continue
        violations.append(
            ConstraintViolation(
                code="H7",
                message=(
                    f"Room-sharing policy '{result.policy_name}' returned "
                    f"{result.decision.value} for room '{room_id}': "
                    f"{result.reason}"
                ),
                entities=(room_id, *sorted(component_exams)),
                unverified=result.unverifiable,
                policy_name=result.policy_name,
            )
        )
    return tuple(violations)


def find_room_violations(
    problem: SchedulingProblem,
    assignments: Mapping[str, str],
    allocations: Mapping[str, Sequence[RoomAllocation]],
    sharing_policy: RoomSharingPolicy | None = None,
) -> tuple[ConstraintViolation, ...]:
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    rooms = {room.id: room for room in problem.dataset.rooms}
    index = problem.time_index
    violations: list[ConstraintViolation] = []
    if index is None:
        return ()
    grouped: dict[str, list[AllocationInterval]] = defaultdict(list)

    for exam_id in sorted(assignments):
        examination = examinations.get(exam_id)
        if examination is None:
            continue
        timeslot_id = assignments[exam_id]
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is None:
            violations.append(
                ConstraintViolation(
                    code="H13",
                    message=(
                        f"Examination '{exam_id}' references unknown timeslot "
                        f"'{timeslot_id}'."
                    ),
                    entities=(exam_id, timeslot_id),
                )
            )
            continue
        for allocation in allocations.get(exam_id, ()):
            room = rooms.get(allocation.room_id)
            if room is None:
                violations.append(
                    ConstraintViolation(
                        code="H13",
                        message=(
                            f"Allocation for '{exam_id}' references unknown room "
                            f"'{allocation.room_id}'."
                        ),
                        entities=(exam_id, allocation.room_id),
                    )
                )
                continue
            if not availability_covers(room, interval):
                violations.append(
                    ConstraintViolation(
                        code="H8",
                        message=(
                            f"Room '{allocation.room_id}' is unavailable for "
                            f"examination '{exam_id}' in timeslot '{timeslot_id}'."
                        ),
                        entities=(exam_id, timeslot_id, allocation.room_id),
                    )
                )
            grouped[allocation.room_id].append(
                AllocationInterval(
                    exam_id=exam_id,
                    room_id=allocation.room_id,
                    student_ids=frozenset(allocation.student_ids),
                    start_at=interval.start_at,
                    end_at=interval.end_at,
                )
            )

    for room_id in sorted(grouped):
        views = tuple(grouped[room_id])
        room = rooms.get(room_id)
        if room is None:
            continue
        peak, peak_at = peak_occupancy(views)
        capacity = usable_capacity_for_room(problem, room_id)
        if peak > capacity:
            violations.append(
                ConstraintViolation(
                    code="H6",
                    message=(
                        f"Room '{room_id}' occupancy {peak} exceeds usable "
                        f"capacity {capacity}"
                        + (f" at {peak_at.isoformat()}." if peak_at else ".")
                    ),
                    entities=(room_id,),
                )
            )
        violations.extend(
            sharing_violations_from_views(
                room_id,
                views,
                sharing_policy,
            )
        )

    return tuple(violations)
