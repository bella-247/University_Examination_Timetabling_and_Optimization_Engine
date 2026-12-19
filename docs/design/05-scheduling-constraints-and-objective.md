# 5. Scheduling Constraints and Objective Function

## 5.1 Overview

The scheduling problem contains two categories of constraints:

- Hard constraints H1–H14 determine whether a timetable is feasible.
- Soft objectives S1–S5 determine the quality of a feasible timetable.

Hard constraints are mandatory. The optimizer must never sacrifice a hard constraint to improve a soft-objective value, and hard-constraint violations must not be hidden inside the objective function.

## 5.2 Time and Assignment Foundations

Let each Timeslot \(t\) have an actual start datetime and end datetime derived from its date and referenced TimePeriod. An examination assigned to \(t\) starts at the period's start time, and its actual end datetime is:

\[
End(e)=Start(t)+duration(e)
\]

The duration must fit inside the timeslot. Because different Timeslot definitions may overlap in actual time, temporal checks must use actual start and end datetimes, not timeslot identifiers alone.

A complete timetable \(S\) assigns each logical examination \(e\):

- Exactly one Timeslot \(Slot(e)\).
- A set of room allocations covering every enrolled student of \(e\).
- Each room allocation identifies one room and a set of enrolled students assigned to that room.

## 5.3 Hard Constraints

### H1: Complete Examination Assignment

Every logical examination must be scheduled exactly once.

\[
\forall e\in Exams,\quad Assigned(e)=1
\]

Each examination has exactly one assigned Timeslot.

### H2: Cohort Synchronization

An examination is a logical assessment belonging to exactly one cohort `(department, academic_year)`. All sections belonging to that examination's cohort take the same logical examination simultaneously. A logical examination shall have one scheduling assignment; there shall be no section-specific timeslot for the same common examination.

The same examination's room allocations cover enrolled students across all participating sections of the cohort, with enrollment derived from `Student.exam_ids`. Cross-cohort enrollment is subject to the proposed enrollment policy in document 04; it does not change the cohort of the examination or permit section-specific scheduling.

### H3: No Overlapping Student Examinations

For every student, no two scheduled examinations may overlap in actual time.

For any two examinations \(i\) and \(j\) taken by student \(s\), their actual intervals must not overlap as defined by actual start and end datetimes. Different timeslot identifiers do not guarantee temporal separation when timeslot definitions overlap.

### H4: Minimum Two-Hour Break

For each student, consider their scheduled examinations in chronological order of actual start datetime. For every chronologically consecutive pair \(i,j\):

\[
Start(j)-End(i)\geq 120\text{ minutes}
\]

This constraint is evaluated using actual datetimes derived from dates and time periods, not timeslot identifiers. It applies across dates whenever two examinations are consecutive for that student. The examination end time is the actual start time plus the examination duration.

### H5: Complete Student Room Allocation

Every student enrolled in a scheduled examination must be allocated to a room for that examination. No enrolled student may remain unallocated.

Together with H11, this requires every enrolled student to be allocated to exactly one room per examination.

### H6: Usable Room Capacity

For every room \(r\):

\[
usable\_capacity(r)=floor(physical\_capacity(r)\times factor)
\]

The factor is configurable and defaults to `0.5`.

For every room \(r\) and every point in time, the total number of students allocated to \(r\) across all simultaneous examinations must satisfy:

\[
occupancy(r,t)\leq usable\_capacity(r)
\]

Occupancy is aggregated across all examinations, sections, and allocations using that room at the same time. It is a shared room resource, not a per-examination capacity check. Because timeslots may overlap and examinations may have different durations, capacity must be evaluated using actual room usage intervals (for example, an interval-event sweep over start/end datetimes). The capacity rule does not by itself authorize different examinations to share a room; H7 and the configured policy must also hold.

### H7: Shared-Room Separation and Examination Integrity

When different logical examinations share a room during overlapping actual intervals, the configured room-sharing/separation policy must be satisfied to maintain physical separation and examination integrity.

The policy receives the room, the overlapping allocations (examinations, sections, student counts/rosters as needed), and their actual intervals and returns an explicit allowed, denied, or unverifiable result. The exact physical separation distance, layout, seating arrangement, and integrity rules have not been specified by university requirements; no numeric separation distance or layout rule may be silently invented. Different examinations sharing a room without a configured policy, or when required information is missing, must yield an explicit unverified/policy-unavailable result rather than being accepted as valid.

Blanket room exclusivity shall not be imposed: rooms may host multiple sections and different examinations when usable capacity and the configured policy allow it. Multiple sections taking the same logical examination may share a room without triggering the different-examination separation requirement. These are confirmed requirements; the policy abstraction and explicit unverified reporting are recommended design decisions, and the concrete university policy remains open in document 12.

### H8: Room Availability

Every room allocation must use a room that is permitted for the examination's assigned timeslot, and the room availability must cover the complete examination interval.

A null `available_timeslot_ids` means the room is available/permitted in all timeslots; an empty list means it is available in none; otherwise the assigned timeslot ID must be included in the list. Availability for one timeslot is not inferred from another overlapping timeslot: if a room is available in `TS001` (09:00–12:00) but unavailable in `TS002` (11:00–14:00), an examination assigned to `TS002` must not use the room merely because `TS001` overlaps it. A permitted timeslot is treated as room availability for that timeslot's full period interval; because the examination must fit in its assigned timeslot (H9), this covers the complete examination interval. Actual datetime intervals still govern overlap, break, occupancy, and validation checks; availability is not determined from timeslot IDs alone for overlapping usage. The initial representation cannot express partial unavailability within one period without defining another timeslot/period; that limitation is documented in document 04.

### H9: Examination Duration Fits Timeslot

For every scheduled examination \(e\) assigned to timeslot \(t\):

\[
duration(e)\leq End_{time}(t_{period})-Start_{time}(t_{period})
\]

The examination must fit inside the period on that date.

### H10: Examination Eligibility

An examination must be assigned to a timeslot allowed by its eligibility list, unless its eligibility field is null. An empty eligibility list allows no timeslot.

### H11: No Student Assigned to Multiple Rooms for the Same Examination

For any student and examination, the student shall appear in at most one room allocation. A student must not be split across multiple rooms for the same examination, and must not appear twice in the same allocation.

### H12: No Partial Assignment

A timetable reported as feasible must be complete. Partial examination assignments, partially covered examinations, or incomplete room allocations are not feasible results. A search either produces a complete feasible timetable or reports an explicit non-success status.

### H13: Valid Entity References

All references used by the input and by a solution must refer to existing entities: departments, sections, students, examinations, timeslots, rooms, and time periods. Assignments and room allocations must not reference unknown identifiers.

### H14: Room Allocations Consistent with Examination Assignments

Every room allocation must belong to a scheduled examination and must use that examination's assigned timeslot. Room allocations must:

- Cover only students enrolled in that examination.
- Use rooms permitted/available for the assigned timeslot, covering the complete examination interval.
- Match the examination's single timeslot assignment.
- Cover the examination's full enrollment without orphan allocations or allocations for unscheduled examinations.

### 5.3.1 Constraint Engine and Independent Validation

The constraint and feasibility engine applies H1–H14 during scheduling and optimization to support candidate decisions. It delegates policy-dependent H7 checks to the configured room-sharing/separation policy abstraction and reports policy-unavailable/unverified outcomes explicitly.

The independent validator must recheck H1–H14 against the original input, configuration/policies, and resulting timetable without relying on feasibility flags or cached allocation state supplied by algorithms. For H6, it independently reconstructs actual-interval room occupancy; for H7, it independently re-evaluates sharing policy for different examinations with overlapping intervals; for H8, it rechecks availability semantics and interval coverage. A low objective value or an algorithm success flag never establishes feasibility.

## 5.4 Soft Objectives and Combined Objective Function

The objective function for a feasible timetable \(S\) is:

\[
\boxed{
C(S)=w_f C_f(S)+w_u C_u(S)+w_r C_r(S)+w_s C_s(S)+w_c C_c(S)
}
\]

Lower cost indicates a better timetable. All weights and thresholds are configurable and must be recorded with results and experiments. The numeric default weights are not fixed by this requirements baseline; they must be chosen, documented, and evaluated through sensitivity experiments.

The five soft objectives are:

| ID | Component | Meaning |
|---|---|---|
| S1 | \(C_f\) | Cohort fairness |
| S2 | \(C_u\) | Room utilization |
| S3 | \(C_r\) | Minimize unnecessary room fragmentation |
| S4 | \(C_s\) | Student examination convenience |
| S5 | \(C_c\) | Timetable compactness |

### S1: Cohort Fairness

Cohort fairness is a round-based soft policy for allocating examination opportunities across cohorts.

It shall:

- Evaluate fairness across scheduling rounds and cohorts.
- Account for cohorts having different final numbers of examinations.
- Not require absolute equality between cohorts and not treat differing final totals as violations.
- Avoid a simplistic penalty based only on absolute count differences.
- Distinguish round-based fairness from the final examination totals of cohorts.
- Remain a soft preference, never a hard quota or hard constraint.

The exact formal fairness calculation and round definition are open design decisions tracked in document 12.

### S2: Room Utilization

\(C_u\) measures inefficient use of usable room capacity across room-time usage. It should prefer effective use of usable capacity while respecting shared-room and multi-room possibilities. The exact normalization is configurable and must be deterministic and documented. Room utilization is also reported as an evaluation metric.

### S3: Minimize Unnecessary Room Fragmentation

\(C_r\) penalizes unnecessary fragmentation of examinations across rooms, including unnecessary splitting of an examination into more rooms than needed and unnecessary extra room allocations. Multiple rooms per examination remain valid and are required when capacity, availability, or policy requires them.

### S4: Student Examination Convenience

\(C_s\) aggregates configurable student schedule convenience penalties, such as excessive same-day gaps or excessive daily examination load, using configurable thresholds and penalty functions. The minimum two-hour break is a hard constraint (H4) and must not be duplicated as a soft penalty. The exact set and formulas of convenience preferences shall be configurable and documented.

### S5: Timetable Compactness

\(C_c\) penalizes unnecessary timetable spread, such as using more timeslots, days, or scheduling span than necessary. The exact compactness measure is configurable and deterministic.

## 5.5 Objective Function Requirements

The objective function shall:

- Accept a complete timetable and relevant domain data.
- Calculate each soft component independently.
- Return individual component values and the combined cost.
- Use configurable weights and thresholds.
- Produce deterministic results for identical inputs and configuration.
- Be tested against manually calculated examples.
- Never include hard-constraint violations as ordinary soft penalties.

The independent validator must determine feasibility separately. A low objective cost does not imply feasibility.

## 5.6 Room Utilization Reporting

Room utilization is a reporting metric derived from total student occupancy and usable room capacity across room-time usage. Its computation must handle shared rooms, multiple sections, multiple examinations, and overlapping timeslot intervals consistently. The metric is distinct from feasibility: an invalid occupancy must be reported as a hard-constraint violation, not merely as low utilization.

## 5.7 Constraint Precedence

For every candidate solution:

1. Hard constraints H1–H14 are checked first.
2. Infeasible candidates are rejected or reported as invalid.
3. Soft objectives are calculated only for complete feasible candidates used by the optimizer.
4. Evaluation reports may include diagnostic component values for invalid solutions, but such solutions must never be presented as feasible timetables.
