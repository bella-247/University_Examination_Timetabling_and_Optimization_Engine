# 4. Data Model and Input Specification

## 4.1 Overview

The system accepts a JSON dataset containing:

- Departments.
- Sections.
- Students.
- Examinations.
- Rooms.
- Time periods.
- Timeslots.

The implemented `Dataset` model forbids unknown top-level fields, so arbitrary metadata must be stored outside the dataset JSON. Cohort membership and all enrollment summaries are derived from these authoritative records.

## 4.2 Entity Definitions

### Department

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique department identifier |
| `name` | string | Department name |

### Section

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique section identifier |
| `name` | string | Section name |
| `department_id` | string | Reference to a Department |
| `academic_year` | positive integer | Academic year identifier, such as `2026` |

A cohort is the derived pair `(department_id, academic_year)`. All sections with the same pair belong to the same cohort. A section belongs to exactly one department and one academic year. Sections are not required to have the same number of students, and section size must not be hardcoded.

### Student

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique student identifier |
| `name` | string | Student name |
| `section_id` | string | Reference to exactly one Section |
| `exam_ids` | list of strings | Examinations in which the student is enrolled |

A student belongs to exactly one section. Student records are the single authoritative source of truth for enrollment, and examination enrollment is derived from `Student.exam_ids`.

**Official enrollment policy (cross-cohort enrollment):** a student may be enrolled only in examinations belonging to their own cohort. A student's cohort is derived from their section as `(section.department_id, section.academic_year)`; an examination's cohort is `(examination.department_id, examination.academic_year)`. Cross-cohort enrollment is rejected by official policy; the configuration serializes the policy as `REJECT_CROSS_COHORT` with status `OFFICIAL_CROSS_COHORT_REJECTED`, and legacy `allow_cross_cohort` settings are ignored on reconciliation. No exception toggle is provided; changing this policy requires a separately approved future change. A semantic validation rule compares the student's section-derived cohort with the cohort of every examination in `exam_ids` and reports mismatches as semantic enrollment-policy violations, distinct from structural reference errors.

### Examination

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique logical examination identifier |
| `name` | string | Examination name |
| `department_id` | string | Cohort department for this examination |
| `academic_year` | positive integer | Cohort academic year for this examination |
| `duration_minutes` | positive integer | Required examination duration |
| `eligible_timeslot_ids` | list of strings or null | Permitted timeslots; null means all, empty list means none |

An examination is a logical assessment associated with exactly one cohort `(department_id, academic_year)` and is shared by that cohort. All sections belonging to the examination's cohort take the same logical examination at the same time; no section-specific timeslot assignment is permitted. Student enrollment in the examination is derived from `Student.exam_ids`, subject to the official cross-cohort enrollment policy. Each logical examination receives one timeslot assignment and may receive multiple room allocations covering all enrolled students. An examination with zero enrolled students remains schedulable with an empty room-allocation set and is explicitly reported in dataset summaries, evaluation metrics, UI, and exports.

### Room

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique room identifier |
| `name` | string | Room name |
| `physical_capacity` | positive integer | Raw physical capacity before usable-capacity policy |
| `available_intervals` | list of DateTimeInterval or null | Explicit room availability windows; null means unrestricted, an empty list means unavailable |

The usable capacity is derived from the physical capacity and the configured policy:

\[
usable\_capacity(r)=floor(physical\_capacity(r)\times factor)
\]

The factor defaults to `0.5` and is configurable. Usable capacity is the limit on total occupancy in the room across all simultaneous examinations and sections.

**Room availability semantics:** `available_intervals` is an explicit list of actual datetime availability windows (`start_at`, `end_at`). `null` means unrestricted availability; an empty list means the room is unavailable for the whole horizon; otherwise the complete examination interval `[assigned_period_start, assigned_period_start + duration)` must be covered by the union of the room's availability intervals. Availability permission is never inferred from another overlapping timeslot ID, and overlapping intervals are unioned only during coverage checks. If a room has an availability window covering 09:00–12:00 but none covering 11:00–14:00, an examination assigned to a timeslot starting at 11:00 cannot use the room for 11:00–13:00 merely because one availability window overlaps the examination; the entire examination interval must be covered. DateTimeInterval endpoints must be valid (`end_at > start_at`) and must have consistent timezone awareness within an interval; naive local datetimes are used by the bundled examples and synthetic generator. All temporal overlap, occupancy, eligibility, and validation calculations use actual datetime intervals, never timeslot IDs alone. Availability intervals can express partial-period windows or gaps; they are not a seat-level layout calendar.

Physical separation and examination integrity rules for different examinations sharing a room are not defined by the current Room fields. They require a configurable room-sharing/separation policy interface (see section 4.8) rather than hardcoded seat, zone, or distance fields.

### TimePeriod

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique time period identifier |
| `name` | string | Period name, such as Morning or Afternoon |
| `start_time` | HH:MM string | Time-of-day start |
| `end_time` | HH:MM string | Time-of-day end, strictly after start |

### Timeslot

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Unique timeslot identifier |
| `date` | ISO date string | Calendar date |
| `period_id` | string | Reference to a TimePeriod |

A Timeslot maps to an actual calendar interval using its date and the referenced period's start and end times. Dates may skip days. Timeslot definitions are allowed to overlap; actual datetime intervals are used for all feasibility checks. An examination assigned to a Timeslot starts at the period's start time and must fit within the period's duration.

### TimePeriod Immutability and Historical Consistency

Changing a TimePeriod's `start_time` or `end_time` after Timeslots reference it would silently change those Timeslots' actual intervals and could change the interpretation of an existing timetable. Two approaches were considered:

1. **Immutable referenced TimePeriods (recommended initial design):** once any Timeslot references a TimePeriod ID, changes to that TimePeriod's interval are rejected; a different interval requires a new TimePeriod ID. This keeps Timeslot derivation simple and avoids duplicate time data.
2. **Snapshot Timeslot intervals:** store start and end datetimes on each Timeslot at creation, preserving them if the TimePeriod later changes. This makes historical intervals independent of TimePeriod edits, but duplicates data, adds consistency rules, and introduces an unnecessary temporal abstraction for the initial single-dataset workflow.

**Recommended initial design:** treat referenced TimePeriods as immutable. Any import, update, or merge operation that would alter the start or end of a referenced TimePeriod while retaining its ID must be rejected; create a new TimePeriod for the changed interval. To avoid silent historical reinterpretation, exported timetable results must record the resolved timeslot/period intervals in effect when the schedule was produced. Full Timeslot interval snapshots and temporal versioning are not required in the initial data model; if long-term historical schedule storage is later required, a snapshot or immutable dataset version may be added explicitly. This is a recommended design decision, not a confirmed university policy.

### Cohort (Derived)

| Attribute | Type | Description |
|---|---|---|
| `department_id` | string | Derived from member sections |
| `academic_year` | positive integer | Derived from member sections |
| `section_ids` | list of strings | Derived list of sections in the cohort |

A cohort is not an independently editable input entity; it is derived from Section records. Cohort membership cannot be assigned or edited independently of Section records.

## 4.3 JSON Input Example

```json
{
  "departments": [
    {
      "id": "D001",
      "name": "Software Engineering"
    }
  ],
  "sections": [
    {
      "id": "SEC001",
      "name": "SE-3A",
      "department_id": "D001",
      "academic_year": 2026
    },
    {
      "id": "SEC002",
      "name": "SE-3B",
      "department_id": "D001",
      "academic_year": 2026
    }
  ],
  "students": [
    {
      "id": "S001",
      "name": "Student One",
      "section_id": "SEC001",
      "exam_ids": ["EX001", "EX002"]
    },
    {
      "id": "S002",
      "name": "Student Two",
      "section_id": "SEC002",
      "exam_ids": ["EX001", "EX002"]
    },
    {
      "id": "S003",
      "name": "Student Three",
      "section_id": "SEC002",
      "exam_ids": ["EX001"]
    }
  ],
  "examinations": [
    {
      "id": "EX001",
      "name": "Data Structures",
      "department_id": "D001",
      "academic_year": 2026,
      "duration_minutes": 120,
      "eligible_timeslot_ids": null
    },
    {
      "id": "EX002",
      "name": "Database Systems",
      "department_id": "D001",
      "academic_year": 2026,
      "duration_minutes": 90,
      "eligible_timeslot_ids": ["TS001", "TS002"]
    }
  ],
  "rooms": [
    {
      "id": "R001",
      "name": "Room A",
      "physical_capacity": 40,
      "available_intervals": null
    },
    {
      "id": "R002",
      "name": "Room B",
      "physical_capacity": 60,
      "available_intervals": [
        {
          "start_at": "2027-01-10T08:00:00",
          "end_at": "2027-01-10T12:00:00"
        }
      ]
    }
  ],
  "time_periods": [
    {
      "id": "P001",
      "name": "Morning",
      "start_time": "09:00",
      "end_time": "12:00"
    },
    {
      "id": "P002",
      "name": "Afternoon",
      "start_time": "13:00",
      "end_time": "16:00"
    }
  ],
  "timeslots": [
    {
      "id": "TS001",
      "date": "2027-01-10",
      "period_id": "P001"
    },
    {
      "id": "TS002",
      "date": "2027-01-10",
      "period_id": "P002"
    },
    {
      "id": "TS003",
      "date": "2027-01-11",
      "period_id": "P001"
    }
  ]
}
```

## 4.4 Input Semantics

1. Student enrollment records (`Student.exam_ids`) are the authoritative enrollment source; no independent examination-enrollment list is maintained.
2. Each student belongs to exactly one existing section. Each section belongs to exactly one existing department and has one positive integer academic year. A student's cohort is derived from their section, not independently stored or editable.
3. A cohort is derived from `(department_id, academic_year)` over sections. All sections in the same cohort belong to that cohort; cohort membership is never independently edited.
4. Each logical examination belongs to exactly one cohort `(department_id, academic_year)`. All sections belonging to that cohort take the same logical examination at the same time; the examination has one timeslot assignment shared across the cohort, with no section-specific scheduling.
5. Examination enrollment is derived from student records. Under the **official enrollment policy**, a student may enroll only in examinations whose cohort matches the student's section-derived cohort; cross-cohort enrollments are rejected. Cross-cohort enrollment is a semantic enrollment-policy violation, not a structural reference error.
6. A null `eligible_timeslot_ids` means all timeslots are potentially eligible; an empty list means no timeslot is eligible.
7. `available_intervals` defines explicit actual datetime room availability windows: null means unrestricted, an empty list means unavailable, and otherwise the examination's complete interval must be covered by the union of listed windows. Availability permission is never inferred from an overlapping timeslot ID.
8. Timeslots reference existing time periods; their actual start and end datetimes are derived from the date and referenced period. Timeslots may overlap, and dates may be non-contiguous.
9. For an examination assigned to a timeslot, the examination starts at that timeslot's period start time and must fit before the period end. The complete examination interval must be covered by the room's availability windows (or the room must be unrestricted).
10. **Recommended TimePeriod immutability:** a TimePeriod referenced by any Timeslot is immutable; changing its interval requires a new TimePeriod ID. Any dataset update/merge that attempts to alter a referenced TimePeriod while retaining its ID is rejected. Exports must record resolved timeslot/period intervals used for a schedule. This is a recommended design decision, not a confirmed university rule.
11. Usable room capacity is derived from physical capacity by the configurable policy; it is not an independently editable input field. Usable capacity applies to total occupancy across all simultaneous examinations and sections.
12. Rooms may host multiple sections and different examinations simultaneously when all hard constraints and the configured room-sharing/separation policy are satisfied. Blanket room exclusivity is not a valid assumption.
13. An examination may require one or more room allocations; every enrolled student must appear in exactly one allocation for that examination.
14. Section counts and section sizes are derived from authoritative records and are not fixed constants.
15. Actual datetime intervals are used for all overlap, break, occupancy, and validity checks; timeslot IDs alone never establish temporal separation or capacity safety.
16. Zero-enrollment examinations are valid input. They remain schedulable with no room allocations, contribute no utilization/fragmentation/convenience cost, and must be explicitly reported by summaries, results, evaluation metrics, UI, and exports. They still count as scheduled examinations for coverage and compactness/fairness exam counts.

## 4.5 Input Validation Rules

Validation distinguishes structural errors from semantic policy or scheduling issues.

The input validator shall reject structural errors including:

- Missing required attributes.
- Invalid data types, malformed dates, or malformed HH:MM times.
- Duplicate identifiers within an entity type.
- Duplicate identifiers in a student's `exam_ids`, an examination's eligibility list, or duplicate exact interval definitions in a room's availability list.
- Invalid or non-positive academic-year values, examination durations, or physical room capacities.
- Invalid `DateTimeInterval` values (end not later than start, or mixed timezone-aware/naive endpoints).
- References to nonexistent departments, sections, examinations, rooms, timeslots, or time periods.
- Students whose `section_id` does not exist or is missing.
- Students enrolled in nonexistent examinations.
- Invalid or non-positive examination durations.
- Invalid or non-positive physical room capacities.
- Time periods whose end time is not later than their start time.
- A section missing its department or academic year.

The validator shall accept overlapping timeslot definitions and non-contiguous dates as valid structural input.

Semantic validation shall report actionable issues separately from structural errors, including:

- **Enrollment-policy violations (`ENROLLMENT_POLICY_VIOLATION`):** under the official cross-cohort enrollment policy, a student enrolled in an examination whose `(department_id, academic_year)` differs from the student's section-derived cohort. This is a semantic policy violation (not a structural missing-reference error) and is reported as such; problem construction is blocked for such violations. The configuration always represents the reject policy (`EnrollmentPolicy()` with status `OFFICIAL_CROSS_COHORT_REJECTED`), and legacy exception payloads are reconciled to that official policy.
- **No eligible timeslot (`NO_ELIGIBLE_TIMESLOT`):** an examination has an empty eligibility list or no eligible timeslot whose period duration can fit the examination.
- **Zero usable capacity (`ZERO_USABLE_CAPACITY`):** a room's `floor(physical_capacity * capacity_factor)` is zero.
- **TimePeriod immutability violations:** the update helper `validate_dataset_update(previous, updated)` rejects changing the start/end interval of a TimePeriod ID referenced by previous or updated Timeslots; a changed interval must use a new TimePeriod ID. Stateless single-file imports cannot detect history by themselves, so callers performing merges/updates should use this helper. Resolved timeslot/period intervals are also recorded in timetable exports.
- **Scheduling/policy issues:** attempts to schedule different examinations in a shared room are checked during scheduling and independent validation; a missing (unconfigured) separation/integrity policy yields an explicit unverified status rather than being silently treated as allowed or denied. These issues are not reported as syntactic input errors, and missing policy configuration is not converted into an invented allow/deny rule. Zero-enrollment examinations are not semantic errors: they are accepted, scheduled with empty allocations, and reported explicitly in summaries, evaluation metrics, UI, and exports.

## 4.6 Domain and Solution Model Requirements

Implementations use explicit Pydantic domain models (`scheduler.domain.models`, `scheduler.domain.dataset`, `scheduler.domain.timetable`) with `extra="forbid"` rather than passing unstructured dictionaries through the scheduling engine.

A complete timetable solution (`Timetable`) represents:

- A scheduling status.
- For each logical examination: exactly one assigned timeslot in `assignments`.
- For each examination: a tuple of `RoomAllocation(room_id, student_ids)` entries in `allocations`.
- Actual start/end intervals and room occupancy reconstructed from the original dataset/configuration during validation and export (`resolved_timeslots`, `resolved_exam_intervals`, and export metadata), rather than trusted from mutable cached algorithm state.

Every enrolled student of a scheduled examination must appear in exactly one room allocation for that examination. Allocations must belong to the examination's assigned timeslot and use rooms that exist and are available. Shared-room allocations between different examinations must be evaluated against the configured sharing/separation policy; a missing or unverifiable policy must be reported explicitly rather than treated as valid.

## 4.7 Derived Data

The system shall derive:

- Cohorts and cohort section membership from sections.
- Section student counts from student records.
- `exam_to_students` and `student_to_exams` mappings from student enrollment records.
- Enrollment count per examination.
- Usable room capacities from physical capacities and configuration.
- Timeslot actual start and end datetimes from dates and periods.
- Examination actual start and end datetimes for a given assignment.
- Whether each enrollment is within the student's cohort under the official enrollment policy, plus zero-enrollment examination identification.
- Conflict graph adjacency and edge weights.
- Temporal compatibility information for student examination pairs.
- Room occupancy timelines across actual intervals for capacity and shared-room checks.
- Shared-room policy compatibility results or unverified-policy status.

Derived data shall be computed from authoritative input and configuration and shall not be independently editable.

## 4.8 Shared-Room Physical Separation Model

The confirmed requirements allow an examination to use multiple rooms, multiple sections taking the same examination to share a room, and different examinations to share the same physical room simultaneously. Combined occupancy must never exceed usable capacity, and different examinations sharing a room must satisfy physical separation, examination integrity, and operational requirements. The exact separation distance, layout, and seating rules have not been supplied by university requirements; they remain an unresolved policy and no numeric rule may be invented.

### Representation Options Considered

1. **Room seating zones:** divide a room into zones with capacities and separation relationships; allocations target zones. This supports detailed separation checks when an approved layout is supplied, but requires room geometry/layout data and adds allocation complexity.
2. **Physical partitions or separated areas:** model room areas and which areas may host different examinations simultaneously. This is coarser than zones and still requires approved layout/partition data.
3. **Seat-level assignments:** assign every student a seat and evaluate physical distances. This gives the most detail but creates a large state space, requires a seating layout and distance rules, and is unnecessary for the initial system.
4. **Configurable room-sharing policy abstraction:** keep the base room and allocation model simple and evaluate sharing through an explicit policy interface that receives the room, overlapping allocations (examinations, sections, student counts, actual intervals), and approved policy configuration. An approved policy may later use zones/areas if those data are defined.

### What the Domain Model Must Represent

- The implemented Room entity represents `id`, `name`, `physical_capacity`, and `available_intervals`; usable capacity is derived.
- The solution must represent student-level room allocations and actual examination intervals so overlapping room usage can be reconstructed.
- Domain policy abstractions (`domain/policies.py`) must represent the room-sharing/separation policy contract and its configuration/status, including whether required policy information is missing or unverifiable.
- Base Room/Examination entities must not acquire invented distance, seating, or zone fields. Policy-specific layout metadata may be added only when an approved policy explicitly requires it.

### Allocator Decision Rule

When proposing an allocation for examination `E` in room `R`, the allocator first checks H6 by aggregating total student occupancy over actual overlapping intervals in `R`. If any other **different** logical examination has an allocation in `R` whose actual interval overlaps `E`'s interval, the allocator must invoke the configured room-sharing/separation policy with the room, overlapping allocations, candidate allocation, and policy configuration. The policy returns an explicit allowed, denied, or unverifiable result with reasons. Same-logical-examination allocations across multiple sections remain one logical examination and do not trigger the different-examination separation rule. If the policy is missing or cannot evaluate the available data, the allocator must return an explicit policy-unavailable/unverified outcome; it must neither invent a separation rule nor silently claim the sharing is valid. This preserves shared-room support without imposing blanket exclusivity.

### Occupancy Across Overlapping Intervals

For each room, occupancy is built from allocations' actual examination intervals (`period_start` through `exam_start + duration_minutes`) rather than timeslot IDs. Using actual interval boundaries, total occupancy is checked over all simultaneous examinations/sections against usable capacity. Partially overlapping intervals across different timeslot IDs are included. Room availability is checked separately for each examination assignment using the `available_intervals` coverage semantics in section 4.2.

### Independent Validator Verification

The validator reconstructs room allocations, actual intervals, and occupancy from the original input and timetable without trusting allocator state or feasibility flags. It independently checks H6, availability, student coverage, and all allocation consistency rules; for every room where different examinations have overlapping actual intervals, it re-evaluates the sharing/separation policy from the original policy configuration. If the policy is absent or cannot verify required physical separation, the validator must report the check as unverified or violated rather than marking the timetable feasible.

### Recommended Initial Implementation

Use the minimal configurable policy abstraction with room-level/student-count allocations and actual-interval occupancy evaluation; do not implement seat-level assignment or room-zone geometry initially. This keeps the initial implementation testable and avoids overengineering while preserving the ability to support approved zone/partition policies later. Tests should exercise allowed, denied, missing/unverifiable policy outcomes, multiple examinations sharing a room, aggregate occupancy across overlapping intervals, and independent validator detection of invalid sharing. The policy interface and missing-policy reporting are recommended design decisions; the specific university separation/integrity rules remain unresolved and require approval.
