from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Sequence

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import CapacityPolicy
from scheduler.domain.timetable import Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)

class RoomOccupancyEntry:
    room_id: str
    room_name: str
    examination_id: str
    examination_name: str
    timeslot_id: str
    date: date
    start_at: datetime
    end_at: datetime
    student_count: int
    usable_capacity: int
    room_peak_students: int
    overlapping_examination_ids: tuple[str, ...]
    within_usable_capacity: bool

def _room_peak(
    entries: Sequence[RoomOccupancyEntry],
) -> int:
    events: dict[datetime, int] = defaultdict(int)
    for entry in entries:
        if entry.student_count <= 0:
            continue
        events[entry.start_at] += entry.student_count
        events[entry.end_at] -= entry.student_count
    current = 0
    peak = 0
    for timestamp in sorted(events):
        current += events[timestamp]
        peak = max(peak, current)
    return peak


def build_room_occupancy_timeline(
    problem: SchedulingProblem,
    timetable: Timetable,
    capacity_factor: float | None = None,
) -> tuple[RoomOccupancyEntry, ...]:
    index = problem.time_index
    if index is None:
        return ()
    factor = (
        problem.room_requirements.capacity_factor
        if capacity_factor is None
        else capacity_factor
    )
    rooms = {room.id: room for room in problem.dataset.rooms}
    exams = {exam.id: exam for exam in problem.dataset.examinations}
    raw: list[dict[str, object]] = []
    for exam_id in sorted(timetable.assignments):
        examination = exams.get(exam_id)
        if examination is None:
            continue
        timeslot_id = timetable.assignments[exam_id]
        interval = index.examination_interval(
            timeslot_id,
            examination.duration_minutes,
        )
        if interval is None:
            continue
        allocations = timetable.allocations.get(exam_id, ())
        for allocation in sorted(
            allocations,
            key=lambda item: (item.room_id, item.student_ids),
        ):
            room = rooms.get(allocation.room_id)
            if room is None or not allocation.student_ids:
                continue
            raw.append(
                {
                    "room_id": allocation.room_id,
                    "room_name": room.name,
                    "examination_id": exam_id,
                    "examination_name": examination.name,
                    "timeslot_id": timeslot_id,
                    "date": interval.start_at.date(),
                    "start_at": interval.start_at,
                    "end_at": interval.end_at,
                    "student_count": allocation.student_count,
                    "usable_capacity": int(room.physical_capacity * factor),
                }
            )
    by_room: dict[str, list[dict[str, object]]] = defaultdict(list)
    by_room_date: dict[tuple[str, date], list[dict[str, object]]] = defaultdict(list)
    for item in raw:
        room_id = str(item["room_id"])
        by_room[room_id].append(item)
        by_room_date[(room_id, item["date"])].append(item)
    peaks = {
        key: _room_peak(
            tuple(
                RoomOccupancyEntry(
                    room_id=str(item["room_id"]),
                    room_name=str(item["room_name"]),
                    examination_id=str(item["examination_id"]),
                    examination_name=str(item["examination_name"]),
                    timeslot_id=str(item["timeslot_id"]),
                    date=item["date"],
                    start_at=item["start_at"],
                    end_at=item["end_at"],
                    student_count=int(item["student_count"]),
                    usable_capacity=int(item["usable_capacity"]),
                    room_peak_students=0,
                    overlapping_examination_ids=(),
                    within_usable_capacity=True,
                )
                for item in day_items
            )
        )
        for key, day_items in by_room_date.items()
    }
    entries: list[RoomOccupancyEntry] = []
    for room_id in sorted(by_room):
        room_items = by_room[room_id]
        for item in room_items:
            overlapping = tuple(
                sorted(
                    {
                        str(other["examination_id"])
                        for other in room_items
                        if other["examination_id"] != item["examination_id"]
                        and other["start_at"] < item["end_at"]
                        and item["start_at"] < other["end_at"]
                    }
                )
            )
            entry_date = item["date"]
            peak = peaks.get((room_id, entry_date), 0)
            entries.append(
                RoomOccupancyEntry(
                    room_id=room_id,
                    room_name=str(item["room_name"]),
                    examination_id=str(item["examination_id"]),
                    examination_name=str(item["examination_name"]),
                    timeslot_id=str(item["timeslot_id"]),
                    date=entry_date,
                    start_at=item["start_at"],
                    end_at=item["end_at"],
                    student_count=int(item["student_count"]),
                    usable_capacity=int(item["usable_capacity"]),
                    room_peak_students=peak,
                    overlapping_examination_ids=overlapping,
                    within_usable_capacity=(
                        peak <= int(item["usable_capacity"])
                    ),
                )
            )
    entries.sort(
        key=lambda entry: (
            entry.room_id,
            entry.start_at,
            entry.end_at,
            entry.examination_id,
        )
    )
    return tuple(entries)

