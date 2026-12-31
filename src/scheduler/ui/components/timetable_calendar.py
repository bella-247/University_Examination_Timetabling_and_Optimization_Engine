from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import streamlit as st

from scheduler.services import (
    RoomOccupancyEntry,
    TimetableCalendarEvent,
    TimetableCalendarView,
)
from scheduler.ui.calendar_payload import build_timetable_calendar_payload

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_CALENDAR_HTML = (_ASSETS_DIR / "calendar.html").read_text(encoding="utf-8")
_CALENDAR_CSS = (_ASSETS_DIR / "calendar.css").read_text(encoding="utf-8")
_CALENDAR_JS = (_ASSETS_DIR / "calendar.js").read_text(encoding="utf-8")

_TIMETABLE_CALENDAR = st.components.v2.component(
    "timetable_calendar",
    html=_CALENDAR_HTML,
    css=_CALENDAR_CSS,
    js=_CALENDAR_JS,
)


def render_timetable_calendar(
    view: TimetableCalendarView,
    *,
    events: Sequence[TimetableCalendarEvent] | None = None,
    unscheduled: Sequence[TimetableCalendarEvent] | None = None,
    room_entries: Sequence[RoomOccupancyEntry] | None = None,
    focus_date: date | None = None,
    focus_room_id: str | None = None,
    key: str = "timetable_calendar",
) -> Any:
    payload = build_timetable_calendar_payload(
        view,
        events=events,
        unscheduled=unscheduled,
        room_entries=room_entries,
        focus_date=focus_date,
        focus_room_id=focus_room_id,
    )
    return _TIMETABLE_CALENDAR(key=key, data=payload)
