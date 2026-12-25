from collections.abc import Sequence
from datetime import date
from typing import Any

from scheduler.services import (
    RoomOccupancyEntry,
    TimetableCalendarEvent,
    TimetableCalendarView,
)


def _date_payload(value: date) -> dict[str, str]:
    return {
        "iso": value.isoformat(),
        "weekday": value.strftime("%a"),
        "day": f"{value.day:02d}",
        "month": value.strftime("%b"),
        "full": value.strftime("%A %d %B %Y"),
    }


def _event_payload(
    event: TimetableCalendarEvent,
    *,
    section_labels: dict[str, str],
    department_color_indices: dict[str, int],
) -> dict[str, Any]:
    placement = (
        "scheduled"
        if event.date is not None and event.start_at is not None
        else "unresolved"
        if event.scheduled
        else "unscheduled"
    )
    placement_labels = {
        "scheduled": "Scheduled",
        "unresolved": "Unresolved placement",
        "unscheduled": "Unscheduled",
    }
    room_summary = (
        ", ".join(room.room_name for room in event.rooms)
        if event.rooms
        else "No rooms required"
        if event.zero_enrollment
        else "No rooms allocated"
    )
    return {
        "id": event.examination_id,
        "name": event.examination_name,
        "department_id": event.department_id,
        "department_name": event.department_name,
        "department_color_index": department_color_indices.get(
            event.department_id,
            0,
        ),
        "academic_year": event.academic_year,
        "cohort_label": event.cohort_label,
        "section_labels": [
            section_labels.get(section_id, section_id)
            for section_id in event.section_ids
        ],
        "student_count": event.student_count,
        "rooms": [
            {
                "id": room.room_id,
                "name": room.room_name,
                "student_count": room.student_count,
            }
            for room in event.rooms
        ],
        "room_summary": room_summary,
        "timeslot_id": event.timeslot_id or "",
        "period_id": event.period_id or "",
        "period_name": event.period_name or "",
        "date": event.date.isoformat() if event.date is not None else "",
        "start": (
            event.start_at.strftime("%H:%M")
            if event.start_at is not None
            else ""
        ),
        "end": (
            event.end_at.strftime("%H:%M")
            if event.end_at is not None
            else ""
        ),
        "start_at": (
            event.start_at.isoformat() if event.start_at is not None else ""
        ),
        "end_at": event.end_at.isoformat() if event.end_at is not None else "",
        "duration_minutes": event.duration_minutes,
        "placement": placement,
        "placement_label": placement_labels[placement],
        "zero_enrollment": event.zero_enrollment,
    }


def _room_entry_payload(
    entry: RoomOccupancyEntry,
) -> dict[str, Any]:
    return {
        "room_id": entry.room_id,
        "room_name": entry.room_name,
        "date": entry.date.isoformat(),
        "start": entry.start_at.strftime("%H:%M"),
        "end": entry.end_at.strftime("%H:%M"),
        "timeslot_id": entry.timeslot_id,
        "exam_id": entry.examination_id,
        "exam_name": entry.examination_name,
        "students": entry.student_count,
        "usable_capacity": entry.usable_capacity,
        "room_peak": entry.room_peak_students,
        "within_capacity": entry.within_usable_capacity,
        "overlapping": list(entry.overlapping_examination_ids),
    }


def build_timetable_calendar_payload(
    view: TimetableCalendarView,
    *,
    events: Sequence[TimetableCalendarEvent] | None = None,
    unscheduled: Sequence[TimetableCalendarEvent] | None = None,
    room_entries: Sequence[RoomOccupancyEntry] | None = None,
    focus_date: date | None = None,
    focus_room_id: str | None = None,
) -> dict[str, Any]:
    section_labels = {
        option.value: option.label for option in view.section_options
    }
    department_color_indices = {
        option.value: index % 8
        for index, option in enumerate(view.department_options)
    }
    selected_events = tuple(view.events if events is None else events)
    selected_unscheduled = tuple(
        view.unscheduled if unscheduled is None else unscheduled
    )
    visible_exam_ids = {
        event.examination_id
        for event in (*selected_events, *selected_unscheduled)
    }
    selected_room_entries = tuple(
        view.room_entries if room_entries is None else room_entries
    )
    selected_room_entries = tuple(
        entry
        for entry in selected_room_entries
        if entry.examination_id in visible_exam_ids
        and (focus_room_id is None or entry.room_id == focus_room_id)
    )
    period_names = {period.period_id: period.period_name for period in view.periods}
    return {
        "dates": [_date_payload(value) for value in view.dates],
        "periods": [
            {
                "id": period.period_id,
                "name": period.period_name,
                "start": period.start_time,
                "end": period.end_time,
                "overlap_names": [
                    period_names.get(period_id, period_id)
                    for period_id in period.overlapping_period_ids
                ],
            }
            for period in view.periods
        ],
        "events": [
            _event_payload(
                event,
                section_labels=section_labels,
                department_color_indices=department_color_indices,
            )
            for event in selected_events
        ],
        "unscheduled": [
            _event_payload(
                event,
                section_labels=section_labels,
                department_color_indices=department_color_indices,
            )
            for event in selected_unscheduled
        ],
        "room_entries": [
            _room_entry_payload(entry) for entry in selected_room_entries
        ],
        "focus_date": focus_date.isoformat() if focus_date is not None else "",
        "focus_room_id": focus_room_id or "",
    }
