from datetime import date, time
import json

from scheduler.domain.models import Department, Section, TimePeriod, Timeslot
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.preparation import build_scheduling_problem
from scheduler.services.presentation_service import build_timetable_calendar_view
from scheduler.ui.calendar_payload import build_timetable_calendar_payload
from tests.helpers import exam, make_dataset, room, student


def calendar_view():
    dataset = make_dataset(
        examinations=[
            exam("EX1"),
            exam("EX2", department_id="D2"),
            exam("EX4", department_id="D2"),
        ],
        rooms=[room("R1", 20), room("R2", 10)],
        students=[
            student("ST1", ["EX1"], "S1"),
            student("ST2", ["EX2"], "S2"),
        ],
        sections=[
            Section(
                id="S1",
                name="Section 1",
                department_id="D1",
                academic_year=1,
            ),
            Section(
                id="S2",
                name="Section 2",
                department_id="D2",
                academic_year=1,
            ),
        ],
        periods=[
            TimePeriod(
                id="P1",
                name="Morning",
                start_time=time(9, 0),
                end_time=time(12, 0),
            ),
            TimePeriod(
                id="P2",
                name="Late morning",
                start_time=time(11, 0),
                end_time=time(13, 0),
            ),
            TimePeriod(
                id="P3",
                name="Afternoon",
                start_time=time(14, 0),
                end_time=time(16, 0),
            ),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 10), period_id="P2"),
            Timeslot(id="TS3", date=date(2027, 1, 11), period_id="P1"),
        ],
    ).model_copy(
        update={
            "departments": [
                Department(id="D1", name="Computing"),
                Department(id="D2", name="Mathematics"),
            ]
        }
    )
    problem = build_scheduling_problem(dataset)
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS2"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            ),
            "EX2": (
                RoomAllocation(room_id="R2", student_ids=("ST2",)),
            ),
        },
    )
    return build_timetable_calendar_view(problem, timetable)


def test_payload_serializes_dates_periods_events_and_room_entries():
    view = calendar_view()
    payload = build_timetable_calendar_payload(
        view,
        focus_date=date(2027, 1, 10),
        focus_room_id="R1",
    )

    assert [item["iso"] for item in payload["dates"]] == [
        "2027-01-10",
        "2027-01-11",
    ]
    assert payload["dates"][0]["weekday"] == "Sun"
    assert payload["dates"][0]["day"] == "10"
    assert payload["dates"][0]["month"] == "Jan"
    assert payload["dates"][0]["full"] == "Sunday 10 January 2027"

    periods = {item["id"]: item for item in payload["periods"]}
    assert periods["P1"]["overlap_names"] == ["Late morning"]
    assert periods["P2"]["overlap_names"] == ["Morning"]
    assert periods["P3"]["overlap_names"] == []

    events = {item["id"]: item for item in payload["events"]}
    assert list(events) == ["EX1", "EX2"]
    first = events["EX1"]
    assert first["placement"] == "scheduled"
    assert first["placement_label"] == "Scheduled"
    assert first["department_name"] == "Computing"
    assert first["department_color_index"] == 0
    assert first["section_labels"] == ["S1 · Section 1"]
    assert first["room_summary"] == "Room R1"
    assert first["start"] == "09:00"
    assert first["end"] == "11:00"
    assert first["period_name"] == "Morning"
    assert first["student_count"] == 1
    assert not first["zero_enrollment"]
    assert events["EX2"]["department_color_index"] == 1

    unscheduled = payload["unscheduled"][0]
    assert unscheduled["id"] == "EX4"
    assert unscheduled["placement"] == "unscheduled"
    assert unscheduled["placement_label"] == "Unscheduled"
    assert unscheduled["zero_enrollment"]
    assert unscheduled["room_summary"] == "No rooms required"
    assert unscheduled["department_color_index"] == 1

    assert payload["focus_date"] == "2027-01-10"
    assert payload["focus_room_id"] == "R1"
    assert [item["room_id"] for item in payload["room_entries"]] == ["R1"]
    assert payload["room_entries"][0]["exam_id"] == "EX1"
    assert "student_ids" not in json.dumps(payload)
    assert "ST1" not in json.dumps(payload)


def test_payload_filters_events_room_entries_and_unscheduled_items():
    view = calendar_view()
    payload = build_timetable_calendar_payload(
        view,
        events=(view.events[0],),
        unscheduled=(),
        room_entries=view.room_entries,
    )

    assert [item["id"] for item in payload["events"]] == ["EX1"]
    assert payload["unscheduled"] == []
    assert [item["room_id"] for item in payload["room_entries"]] == ["R1"]

    hidden_room = build_timetable_calendar_payload(
        view,
        events=(view.events[0],),
        unscheduled=(),
        room_entries=view.room_entries,
        focus_room_id="R2",
    )
    assert hidden_room["room_entries"] == []


def test_payload_marks_assigned_but_unresolved_events():
    dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 20)],
        students=[student("ST1", ["EX1"])],
    )
    problem = build_scheduling_problem(dataset)
    view = build_timetable_calendar_view(
        problem,
        Timetable(assignments={"EX1": "MISSING"}),
    )
    payload = build_timetable_calendar_payload(view)

    event = payload["unscheduled"][0]
    assert event["id"] == "EX1"
    assert event["placement"] == "unresolved"
    assert event["placement_label"] == "Unresolved placement"
    assert event["date"] == ""
    assert event["start"] == ""
    assert event["end"] == ""
