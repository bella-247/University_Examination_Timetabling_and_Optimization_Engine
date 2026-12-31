from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Sequence

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import CapacityPolicy
from scheduler.domain.timetable import Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


from scheduler.services.presentation.academic_views import (
    _exam_sections,
    build_exam_section_map,
    examination_cohort_label,
)
from scheduler.services.presentation.capacity_views import (
    PeakDemandSummary,
    build_peak_demand_summary,
)
from scheduler.services.presentation.room_views import RoomOccupancyEntry, build_room_occupancy_timeline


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
    peak_demand: PeakDemandSummary | None = None

def _named_option(value: str, name: str) -> CalendarFilterOption:
    normalized = name.strip()
    label = value if not normalized or normalized == value else f"{value} · {normalized}"
    return CalendarFilterOption(value=value, label=label)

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
        peak_demand=build_peak_demand_summary(
            problem,
            timetable,
            capacity_factor=capacity_factor,
        ),
    )

