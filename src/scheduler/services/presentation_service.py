from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Sequence

from scheduler.domain.dataset import Dataset
from scheduler.domain.timetable import Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)
class CohortMembershipView:
    department_id: str
    academic_year: int
    section_ids: tuple[str, ...]
    student_ids: tuple[str, ...]
    examination_ids: tuple[str, ...]

    @property
    def cohort_key(self) -> tuple[str, int]:
        return (self.department_id, self.academic_year)


@dataclass(frozen=True)
class SectionMembershipView:
    section_id: str
    section_name: str
    department_id: str
    academic_year: int
    student_ids: tuple[str, ...]
    examination_ids: tuple[str, ...]


@dataclass(frozen=True)
class TimePeriodStatusView:
    period_id: str
    period_name: str
    start_time: str
    end_time: str
    timeslot_ids: tuple[str, ...]
    referenced: bool
    immutable: bool
    resolved_interval_count: int
    earliest_start: datetime | None
    latest_end: datetime | None

    @property
    def status(self) -> str:
        return "REFERENCED_IMMUTABLE" if self.referenced else "UNREFERENCED"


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


@dataclass(frozen=True)
class TimetableGrouping:
    group_by: str
    label: str
    examination_ids: tuple[str, ...]


@dataclass(frozen=True)
class CalendarFilterOption:
    value: str
    label: str


@dataclass(frozen=True)
class CalendarPeriodView:
    period_id: str
    period_name: str
    start_time: str
    end_time: str
    overlapping_period_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class CalendarRoomAllocationView:
    room_id: str
    room_name: str
    student_count: int


@dataclass(frozen=True)
class TimetableCalendarEvent:
    examination_id: str
    examination_name: str
    department_id: str
    department_name: str
    academic_year: int
    cohort_label: str
    section_ids: tuple[str, ...]
    student_count: int
    rooms: tuple[CalendarRoomAllocationView, ...]
    timeslot_id: str | None
    period_id: str | None
    period_name: str | None
    date: date | None
    start_at: datetime | None
    end_at: datetime | None
    duration_minutes: int
    scheduled: bool
    zero_enrollment: bool


@dataclass(frozen=True)
class TimetableCalendarView:
    dates: tuple[date, ...]
    periods: tuple[CalendarPeriodView, ...]
    events: tuple[TimetableCalendarEvent, ...]
    unscheduled: tuple[TimetableCalendarEvent, ...]
    room_entries: tuple[RoomOccupancyEntry, ...]
    department_options: tuple[CalendarFilterOption, ...]
    academic_years: tuple[int, ...]
    section_options: tuple[CalendarFilterOption, ...]
    room_options: tuple[CalendarFilterOption, ...]


def _named_option(value: str, name: str) -> CalendarFilterOption:
    normalized = name.strip()
    label = value if not normalized or normalized == value else f"{value} · {normalized}"
    return CalendarFilterOption(value=value, label=label)


def build_cohort_membership_views(
    dataset: Dataset,
) -> tuple[CohortMembershipView, ...]:
    sections_by_cohort: dict[tuple[str, int], list[str]] = defaultdict(list)
    exams_by_cohort: dict[tuple[str, int], list[str]] = defaultdict(list)
    students_by_section: dict[str, list[str]] = defaultdict(list)
    for section in dataset.sections:
        sections_by_cohort[(section.department_id, section.academic_year)].append(
            section.id
        )
    for examination in dataset.examinations:
        exams_by_cohort[
            (examination.department_id, examination.academic_year)
        ].append(examination.id)
    for student in dataset.students:
        students_by_section[student.section_id].append(student.id)
    views: list[CohortMembershipView] = []
    for cohort in sorted(set(sections_by_cohort) | set(exams_by_cohort)):
        section_ids = tuple(sorted(sections_by_cohort.get(cohort, ())))
        student_ids = tuple(
            sorted(
                {
                    student_id
                    for section_id in section_ids
                    for student_id in students_by_section.get(section_id, ())
                }
            )
        )
        views.append(
            CohortMembershipView(
                department_id=cohort[0],
                academic_year=cohort[1],
                section_ids=section_ids,
                student_ids=student_ids,
                examination_ids=tuple(
                    sorted(exams_by_cohort.get(cohort, ()))
                ),
            )
        )
    return tuple(views)


def build_section_membership_views(
    dataset: Dataset,
) -> tuple[SectionMembershipView, ...]:
    students_by_section: dict[str, list[str]] = defaultdict(list)
    exams_by_section: dict[str, set[str]] = defaultdict(set)
    student_by_id = {student.id: student for student in dataset.students}
    for student in dataset.students:
        students_by_section[student.section_id].append(student.id)
        exams_by_section[student.section_id].update(student.exam_ids)
    views: list[SectionMembershipView] = []
    for section in sorted(dataset.sections, key=lambda item: item.id):
        student_ids = tuple(sorted(students_by_section.get(section.id, ())))
        enrolled_exams = set(exams_by_section.get(section.id, set()))
        for student_id in student_ids:
            student = student_by_id.get(student_id)
            if student is not None:
                enrolled_exams.update(student.exam_ids)
        views.append(
            SectionMembershipView(
                section_id=section.id,
                section_name=section.name,
                department_id=section.department_id,
                academic_year=section.academic_year,
                student_ids=student_ids,
                examination_ids=tuple(sorted(enrolled_exams)),
            )
        )
    return tuple(views)


def build_time_period_status_views(
    dataset: Dataset,
) -> tuple[TimePeriodStatusView, ...]:
    timeslots_by_period: dict[str, list] = defaultdict(list)
    for timeslot in dataset.timeslots:
        timeslots_by_period[timeslot.period_id].append(timeslot)
    period_by_id = {period.id: period for period in dataset.time_periods}
    views: list[TimePeriodStatusView] = []
    for period in sorted(dataset.time_periods, key=lambda item: item.id):
        slots = sorted(
            timeslots_by_period.get(period.id, ()),
            key=lambda item: (item.date, item.id),
        )
        valid_slots = [
            slot for slot in slots if slot.period_id in period_by_id
        ]
        resolved = [
            (
                datetime.combine(slot.date, period.start_time),
                datetime.combine(slot.date, period.end_time),
            )
            for slot in valid_slots
        ]
        views.append(
            TimePeriodStatusView(
                period_id=period.id,
                period_name=period.name,
                start_time=period.start_time.isoformat(),
                end_time=period.end_time.isoformat(),
                timeslot_ids=tuple(slot.id for slot in slots),
                referenced=bool(slots),
                immutable=bool(slots),
                resolved_interval_count=len(resolved),
                earliest_start=(
                    min(item[0] for item in resolved) if resolved else None
                ),
                latest_end=(
                    max(item[1] for item in resolved) if resolved else None
                ),
            )
        )
    referenced_ids = {view.period_id for view in views}
    for period_id in sorted(set(period_by_id) - referenced_ids):
        period = period_by_id[period_id]
        views.append(
            TimePeriodStatusView(
                period_id=period.id,
                period_name=period.name,
                start_time=period.start_time.isoformat(),
                end_time=period.end_time.isoformat(),
                timeslot_ids=(),
                referenced=False,
                immutable=False,
                resolved_interval_count=0,
                earliest_start=None,
                latest_end=None,
            )
        )
    return tuple(sorted(views, key=lambda item: item.period_id))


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


def build_timetable_calendar_view(
    problem: SchedulingProblem,
    timetable: Timetable,
    capacity_factor: float | None = None,
) -> TimetableCalendarView:
    dataset = problem.dataset
    index = problem.time_index
    departments = {item.id: item.name for item in dataset.departments}
    sections_by_id = {item.id: item for item in dataset.sections}
    rooms_by_id = {item.id: item for item in dataset.rooms}
    periods_by_id = {item.id: item for item in dataset.time_periods}
    timeslots_by_id = {item.id: item for item in dataset.timeslots}
    for item in dataset.sections:
        departments.setdefault(item.department_id, item.department_id)
    for item in dataset.examinations:
        departments.setdefault(item.department_id, item.department_id)

    period_rows: list[CalendarPeriodView] = []
    for period in sorted(
        dataset.time_periods,
        key=lambda item: (item.start_time, item.end_time, item.id),
    ):
        overlapping = tuple(
            sorted(
                other.id
                for other in dataset.time_periods
                if other.id != period.id
                and other.start_time < period.end_time
                and period.start_time < other.end_time
            )
        )
        period_rows.append(
            CalendarPeriodView(
                period_id=period.id,
                period_name=period.name,
                start_time=period.start_time.isoformat(timespec="minutes"),
                end_time=period.end_time.isoformat(timespec="minutes"),
                overlapping_period_ids=overlapping,
            )
        )

    section_map = build_exam_section_map(problem)
    events: list[TimetableCalendarEvent] = []
    unscheduled: list[TimetableCalendarEvent] = []
    for examination in sorted(
        dataset.examinations,
        key=lambda item: item.id,
    ):
        timeslot_id = timetable.assignments.get(examination.id)
        event_date: date | None = None
        start_at: datetime | None = None
        end_at: datetime | None = None
        period_id: str | None = None
        period_name: str | None = None
        if timeslot_id is not None and index is not None:
            interval = index.examination_interval(
                timeslot_id,
                examination.duration_minutes,
            )
            slot = timeslots_by_id.get(timeslot_id)
            period = (
                periods_by_id.get(slot.period_id)
                if slot is not None
                else None
            )
            if interval is not None and period is not None:
                event_date = interval.start_at.date()
                start_at = interval.start_at
                end_at = interval.end_at
                period_id = period.id
                period_name = period.name
        room_views = tuple(
            CalendarRoomAllocationView(
                room_id=allocation.room_id,
                room_name=(
                    rooms_by_id[allocation.room_id].name
                    if allocation.room_id in rooms_by_id
                    else allocation.room_id
                ),
                student_count=allocation.student_count,
            )
            for allocation in sorted(
                timetable.allocations.get(examination.id, ()),
                key=lambda item: (item.room_id, item.student_ids),
            )
        )
        student_count = len(
            problem.enrollment_index.students_for_exam(examination.id)
        )
        event = TimetableCalendarEvent(
            examination_id=examination.id,
            examination_name=examination.name,
            department_id=examination.department_id,
            department_name=departments.get(
                examination.department_id,
                examination.department_id,
            ),
            academic_year=examination.academic_year,
            cohort_label=examination_cohort_label(
                examination.department_id,
                examination.academic_year,
            ),
            section_ids=section_map.get(examination.id, ()),
            student_count=student_count,
            rooms=room_views,
            timeslot_id=timeslot_id,
            period_id=period_id,
            period_name=period_name,
            date=event_date,
            start_at=start_at,
            end_at=end_at,
            duration_minutes=examination.duration_minutes,
            scheduled=timeslot_id is not None,
            zero_enrollment=student_count == 0,
        )
        if (
            event.date is not None
            and event.start_at is not None
            and event.end_at is not None
            and event.period_id is not None
        ):
            events.append(event)
        else:
            unscheduled.append(event)

    events.sort(
        key=lambda item: (
            item.date or date.max,
            item.start_at or datetime.max,
            item.examination_id,
        )
    )
    unscheduled.sort(key=lambda item: item.examination_id)

    dates = tuple(sorted({item.date for item in dataset.timeslots}))
    department_options = tuple(
        _named_option(department_id, name)
        for department_id, name in sorted(departments.items())
    )
    academic_years = tuple(
        sorted(
            {item.academic_year for item in dataset.sections}
            | {item.academic_year for item in dataset.examinations}
        )
    )
    section_options = tuple(
        _named_option(section.id, sections_by_id[section.id].name)
        for section in sorted(dataset.sections, key=lambda item: item.id)
    )
    room_options = tuple(
        _named_option(room.id, room.name)
        for room in sorted(dataset.rooms, key=lambda item: item.id)
    )
    return TimetableCalendarView(
        dates=dates,
        periods=tuple(period_rows),
        events=tuple(events),
        unscheduled=tuple(unscheduled),
        room_entries=build_room_occupancy_timeline(
            problem,
            timetable,
            capacity_factor=capacity_factor,
        ),
        department_options=department_options,
        academic_years=academic_years,
        section_options=section_options,
        room_options=room_options,
    )


def _exam_sections(
    problem: SchedulingProblem,
    exam_id: str,
) -> tuple[str, ...]:
    sections_by_id = {
        section.id: section for section in problem.dataset.sections
    }
    section_ids: set[str] = set()
    for student_id in problem.enrollment_index.students_for_exam(exam_id):
        student = next(
            (
                item
                for item in problem.dataset.students
                if item.id == student_id
            ),
            None,
        )
        if student is not None and student.section_id in sections_by_id:
            section_ids.add(student.section_id)
    if not section_ids:
        exams = {
            examination.id: examination
            for examination in problem.dataset.examinations
        }
        examination = exams.get(exam_id)
        if examination is not None:
            section_ids.update(
                problem.cohort_index.sections_for_cohort(
                    examination.department_id,
                    examination.academic_year,
                )
            )
    return tuple(sorted(section_ids))


def build_exam_section_map(
    problem: SchedulingProblem,
) -> dict[str, tuple[str, ...]]:
    return {
        examination.id: _exam_sections(problem, examination.id)
        for examination in sorted(
            problem.dataset.examinations,
            key=lambda item: item.id,
        )
    }


def examination_cohort_label(
    department_id: str,
    academic_year: int,
) -> str:
    return f"{department_id} / Year {academic_year}"


def build_timetable_groupings(
    problem: SchedulingProblem,
    group_by: str,
) -> tuple[TimetableGrouping, ...]:
    normalized = group_by.strip().lower()
    if normalized not in {"cohort", "section"}:
        raise ValueError("group_by must be 'cohort' or 'section'.")
    grouped: dict[str, list[str]] = defaultdict(list)
    if normalized == "cohort":
        for examination in sorted(
            problem.dataset.examinations,
            key=lambda item: item.id,
        ):
            label = examination_cohort_label(
                examination.department_id,
                examination.academic_year,
            )
            grouped[label].append(examination.id)
    else:
        section_by_id = {
            section.id: section for section in problem.dataset.sections
        }
        section_map = build_exam_section_map(problem)
        for examination in sorted(
            problem.dataset.examinations,
            key=lambda item: item.id,
        ):
            section_ids = section_map.get(examination.id, ())
            if not section_ids:
                grouped["Unassigned"].append(examination.id)
                continue
            for section_id in section_ids:
                section = section_by_id.get(section_id)
                if section is None:
                    grouped["Unassigned"].append(examination.id)
                    continue
                label = (
                    f"{section.id} ({section.department_id} / "
                    f"Year {section.academic_year})"
                )
                grouped[label].append(examination.id)
    return tuple(
        TimetableGrouping(
            group_by=normalized,
            label=label,
            examination_ids=tuple(sorted(set(exam_ids))),
        )
        for label, exam_ids in sorted(grouped.items())
    )
