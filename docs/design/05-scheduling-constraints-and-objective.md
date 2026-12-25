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

The same examination's room allocations cover enrolled students across all participating sections of the cohort, with enrollment derived from `Student.exam_ids`. Under the official enrollment policy in document 04, cross-cohort enrollment is rejected as a semantic enrollment-policy violation; it does not change the cohort of the examination or permit section-specific scheduling.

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

A null `available_intervals` means the room is unrestricted; an empty list means it is unavailable; otherwise the complete examination interval must be covered by the union of the room's explicit availability windows. Availability permission is never inferred from an overlapping timeslot ID: if a room's only window covers 09:00–12:00 and an examination is assigned to a timeslot starting 11:00 for two hours, the interval 11:00–13:00 is not covered and the room is invalid for that examination. Actual datetime intervals govern overlap, break, occupancy, coverage, and validation checks; timeslot IDs alone never establish availability across overlapping timeslots.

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

The independent validator must recheck H1–H14 against the original input, configuration/policies, and resulting timetable without relying on feasibility flags or cached allocation state supplied by algorithms. For H2, it directly compares examinations with their cohort index's expected examinations and emits synchronization violations independently; for H6, it independently reconstructs actual-interval room occupancy; for H7, it independently re-evaluates sharing policy for different examinations with overlapping intervals; for H8, it rechecks availability semantics and interval coverage. A low objective value or an algorithm success flag never establishes feasibility.

### 5.3.2 Zero-Enrollment Examinations and Unscheduled Results

An examination with no enrolled students is not automatically invalid. It remains a logical examination subject to H1–H14 and may be scheduled to a feasible timeslot with an empty room-allocation set; its zero-enrollment status must be reported explicitly in dataset summaries, results, evaluation metrics, and exports. It still contributes a scheduled examination assignment and therefore participates in timeslot/day compactness and scheduled-exam fairness counts, while contributing no student allocation, utilization, fragmentation, or convenience burden. Algorithms must also report expected-but-unscheduled examination IDs rather than silently treating a partial assignment as complete.

## 5.4 Soft Objectives and Combined Objective Function

The objective function for a feasible timetable \(S\) is:

\[
\boxed{
C(S)=w_f C_f(S)+w_u C_u(S)+w_r C_r(S)+w_s C_s(S)+w_c C_c(S)
}
\]

Lower cost indicates a better timetable. All weights and thresholds are configurable and must be recorded with results and experiments. Implemented defaults use equal weights `w_f = w_u = w_r = w_s = w_c = 1.0`, `fairness_round_unit = "timeslot"`, `max_exams_per_student_per_day = 2`, `same_day_gap_threshold_minutes = 180`, and unit weight on each sub-penalty. These defaults are operational experimental starting values only; they are not established university policy or empirically proven optimal, and must be evaluated through sensitivity experiments and confirmed with the university. Each component is dimensionless except that S4 combines exam-count load excess with hour-converted gap excess through configurable sub-weights, so component magnitudes are not directly interchangeable without the configured weights.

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

The implemented round-based calculation (`fairness_round_unit` = `"timeslot"` by default, or `"day"`) ranks only distinct rounds actually used by scheduled examinations in chronological order (`round_count` used rounds; timeslots sorted by actual start/end with timeslot-ID tie-break, or calendar dates sorted chronologically, not by all configured timeslots/days). Each cohort's scheduled examinations receive normalized positions `rank / (round_count - 1)` (0 when at most one round is used), where `rank` is the zero-based index in the sorted used rounds. The fairness value is the exam-count-weighted population variance of cohort mean normalized positions:

\[
C_f = \frac{\sum_c n_c (\mu_c - \bar{\mu})^2}{\sum_c n_c}
\]

where `n_c` is the cohort's scheduled examination count (including zero-enrollment scheduled exams, not student enrollment), `μ_c` is its mean normalized position, and `\bar{μ}` is the exam-count-weighted overall mean. With normalized positions in `[0,1]`, `C_f` is dimensionless and lies in `[0, 0.25]` (0 when no examinations or at most one used round). Differing final counts are therefore accounted for without imposing absolute equality; the metric does not otherwise penalize cohorts merely for having different overall examination totals. The choice of round unit and the institutional acceptability of this formula remain subject to sensitivity evaluation and university confirmation.

### S2: Room Utilization

\(C_u\) measures inefficient use of usable room capacity across room-time usage. Only allocations with nonempty student IDs and valid examination intervals are considered. For each room with positive usable capacity, the implemented utilization ratio divides total student-minutes by total usable-capacity-minutes, accumulated over atomic actual-time intervals formed from the start/end boundaries of active nonempty allocations in that room; capacity minutes are counted only over atomic segments where that room has active allocation usage. Student-minutes and capacity-minutes have minute units, so the ratio is dimensionless and is clamped to `[0, 1]`; `C_u = 1 - utilization_ratio` is also dimensionless. Rooms/times with no active nonempty allocation are excluded from both numerator and denominator, so unused room-time is not directly penalized here, while feasibility still enforces H6 (aggregate occupancy) and H8 (availability). Room utilization is also reported as an evaluation metric. This computation does not re-filter allocations by availability or policy; those remain hard-constraint checks.

### S3: Minimize Unnecessary Room Fragmentation

\(C_r\) penalizes unnecessary fragmentation of examinations across rooms, including unnecessary splitting of an examination into more rooms than needed and unnecessary extra room allocations. Multiple rooms per examination remain valid and are required when capacity, availability, or policy requires them. For each scheduled examination with positive enrollment that uses more than one distinct non-empty room, the implemented penalty adds `max(0, used_rooms - minimum_rooms)`, where `minimum_rooms = ceil(enrollment / max_usable_capacity_among_rooms_available_for_the_exam_interval)` and maximum usable capacity is taken over rooms whose availability covers the complete examination interval. Examinations without a valid time interval or without any room having positive usable capacity while covering the interval are skipped by this soft calculation; examinations with zero enrollment or at most one used room contribute zero. `used_rooms` counts distinct allocated rooms with nonempty student IDs, and `C_r` is dimensionless in units of excess room allocations (summed across examinations).

### S4: Student Examination Convenience

\(C_s\) aggregates configurable student schedule convenience penalties, such as excessive same-day gaps or excessive daily examination load, using configurable thresholds and penalty functions. The minimum two-hour break is a hard constraint (H4) and is not duplicated as a soft penalty. For each student in the dataset, only scheduled examinations in `Student.exam_ids` with valid intervals are grouped by calendar date and sorted chronologically. The implemented cost sums `load_excess * convenience_load_weight` where `load_excess = max(0, exams_on_day - max_exams_per_student_per_day)` (counted in excess examination occurrences across student-days), plus `(gap_excess_minutes / 60) * convenience_gap_weight` where chronologically consecutive same-day gaps above `same_day_gap_threshold_minutes` contribute `max(0, gap_minutes - threshold_minutes)` converted from minutes to hours by division by 60. Negative/overlapping gaps do not add soft cost but are rejected by H3; gaps exactly at or below the threshold add zero soft cost while H4 still enforces the hard minimum break. The default daily-load threshold is 2, the default same-day gap threshold is 180 minutes, and both sub-penalty weights default to 1.0; all are configurable. Because load excess counts exam-over-threshold occurrences and gap excess is measured in hours, the sub-weights combine different natural units and must be reported with their units in experiments.

### S5: Timetable Compactness

\(C_c\) penalizes unnecessary timetable spread without double-counting total examination count. Only scheduled examinations with valid intervals are considered. The implemented measure sums the excess number of distinct used timeslot identifiers (`max(0, used_timeslots - 1)`, implicit coefficient 1.0, in timeslot-count units), the weighted excess number of distinct used calendar dates (`compactness_day_weight * max(0, used_days - 1)`, in day-count units), and the weighted internal calendar gap (`compactness_span_weight * max(0, span_days - used_days)`, in day-count units), where `span_days = max(used_date) - min(used_date) + 1` and the gap term counts unused calendar days strictly inside the used date span. All weights/sub-weights are configurable and default to 1.0. Note that distinct timeslot identifiers are counted even if their actual intervals overlap; temporal feasibility is checked separately by H3/H4/H6/H8. The total is zero when no examination is scheduled or when all scheduled examinations use one timeslot; zero-enrollment scheduled examinations still count as using a timeslot/date.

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
