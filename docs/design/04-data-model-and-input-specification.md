# 4. Data Model and Input Specification

## 4.1 Overview

The system accepts a JSON dataset containing:

- Metadata.
- Students.
- Examinations.
- Rooms.
- Timeslots.

These entities define the scheduling problem.

## 4.2 Entity Definitions

### Student

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique student identifier |
| `exam_ids` | list of strings | Examinations in which the student is enrolled |

### Examination

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique examination identifier |
| `name` | string | Examination name |
| `duration_minutes` | positive integer | Required examination duration |
| `eligible_slot_ids` | list of strings or null | Permitted timeslots |

### Room

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique room identifier |
| `name` | string | Room name |
| `capacity` | positive integer | Maximum student capacity |
| `available_slot_ids` | list of strings or null | Timeslots when the room is available |

### Timeslot

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique timeslot identifier |
| `date` | ISO date string | Examination date |
| `start_time` | HH:MM string | Start time |
| `end_time` | HH:MM string | End time |

## 4.3 Enrollment Source of Truth

Student records shall be the authoritative source of enrollment information.

The system shall derive:

- Students enrolled in each examination.
- Enrollment count for each examination.
- Examination conflicts.

The system shall not maintain a second independently editable enrollment relationship inside examination records.

## 4.4 JSON Input Example

```json
{
  "metadata": {
    "institution": "AASTU",
    "academic_year": "2026/2027",
    "semester": "Semester 1"
  },
  "students": [
    {
      "id": "S001",
      "exam_ids": ["EX001", "EX002"]
    },
    {
      "id": "S002",
      "exam_ids": ["EX001", "EX003"]
    },
    {
      "id": "S003",
      "exam_ids": ["EX002", "EX003"]
    }
  ],
  "exams": [
    {
      "id": "EX001",
      "name": "Data Structures",
      "duration_minutes": 120,
      "eligible_slot_ids": null
    },
    {
      "id": "EX002",
      "name": "Database Systems",
      "duration_minutes": 90,
      "eligible_slot_ids": ["T001", "T002"]
    },
    {
      "id": "EX003",
      "name": "Operating Systems",
      "duration_minutes": 120,
      "eligible_slot_ids": null
    }
  ],
  "rooms": [
    {
      "id": "R001",
      "name": "Room A",
      "capacity": 60,
      "available_slot_ids": null
    },
    {
      "id": "R002",
      "name": "Room B",
      "capacity": 40,
      "available_slot_ids": ["T001", "T002"]
    }
  ],
  "timeslots": [
    {
      "id": "T001",
      "date": "2027-01-10",
      "start_time": "09:00",
      "end_time": "12:00"
    },
    {
      "id": "T002",
      "date": "2027-01-10",
      "start_time": "13:00",
      "end_time": "16:00"
    },
    {
      "id": "T003",
      "date": "2027-01-11",
      "start_time": "09:00",
      "end_time": "12:00"
    }
  ]
}
```

## 4.5 Input Semantics

1. A null `eligible_slot_ids` means all timeslots are potentially eligible.
2. An empty eligibility list means no timeslots are eligible.
3. A null `available_slot_ids` means the room is available in every timeslot.
4. An empty availability list means the room is unavailable in every timeslot.
5. All examinations start at the beginning of their assigned timeslot.
6. All timeslots must be non-overlapping.
7. Every examination must use exactly one room.
8. Every examination must be assigned exactly once.

## 4.6 Input Validation Rules

The input validator shall reject:

- Duplicate IDs within an entity type.
- Missing required attributes.
- Invalid data types.
- Negative or zero examination durations.
- Negative or zero room capacities.
- Invalid dates or times.
- Timeslots whose end is not later than their start.
- Overlapping timeslots.
- Duplicate examination IDs in a student's enrollment list.
- References to nonexistent examinations.
- References to nonexistent timeslots.
- Examinations without enrolled students in the initial version.

The validator shall also identify examinations that cannot fit in any permitted timeslot.

This is a scheduling feasibility issue, not necessarily a malformed JSON structure.

## 4.7 Domain Model Requirements

The implementation should use explicit domain models rather than passing unstructured dictionaries throughout the scheduling engine.

Pydantic should be used for input parsing and validation.

Internal domain objects should have clear types and responsibilities.

## 4.8 Derived Data

The system shall derive:

- `exam_to_students`: examination-to-student mapping.
- `exam_enrollment`: student count per examination.
- `student_to_exams`: student-to-examination mapping.
- Conflict graph adjacency information.
- Conflict edge weights.

Derived data should be computed from the authoritative enrollment records and should not be independently editable.