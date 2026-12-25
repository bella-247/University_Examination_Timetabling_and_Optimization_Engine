# 3. Functional Requirements

This document defines the observable capabilities the system must provide. The detailed constraints, data contracts, and algorithm rules are specified in documents 04–07.

## 3.1 Input and Configuration Management

### FR-01: JSON Dataset Upload

The system shall allow users to upload a JSON dataset containing departments, sections, students, examinations, rooms, time periods, and timeslots.

### FR-02: Dataset Validation

The system shall validate uploaded datasets before scheduling.

It shall detect:

- Missing required fields.
- Invalid data types.
- Duplicate identifiers within each entity type.
- Duplicate identifiers inside list fields, such as a student's `exam_ids`, an examination's eligible timeslot list, or a room's availability list.
- Invalid references to nonexistent departments, sections, examinations, rooms, time periods, or timeslots.
- Students without a valid section.
- Invalid examination durations or room physical capacities.
- Invalid Period definitions where the end time is not later than the start time.
- Invalid examination eligibility or room availability references.
- Semantic immutability violations from attempts to change the interval of a TimePeriod referenced by existing Timeslots while retaining the same period ID; a changed interval requires a new TimePeriod ID.

Validation shall treat overlapping timeslot definitions as permitted and shall not require dates to be contiguous. Semantic scheduling issues such as an examination that fits no eligible timeslot or a room with zero usable capacity shall be reported separately from malformed input.

Validation shall distinguish structural errors from semantic policy violations. Under the official cross-cohort enrollment policy, a student enrolled in an examination whose `(department_id, academic_year)` differs from the student's section-derived cohort must be reported as a semantic enrollment-policy violation, not as a malformed reference. No exception is provided in the current UI/configuration; legacy exception settings are ignored during reconciliation. Zero-enrollment examinations are not validation errors and must be reported explicitly.

The system shall provide meaningful validation errors and make the official enrollment policy and unconfigured room-sharing policy status visible.

### FR-03: Sample Dataset

The system shall provide at least one synthetic sample dataset illustrating the academic hierarchy, sections, cohorts, enrollment, rooms, and time periods.

### FR-04: Configurable Scheduling Policies

The system shall allow configuration of:

- The usable-capacity factor, defaulting to `0.5`, applied as `usable_capacity = floor(physical_capacity * factor)`.
- The room-sharing/separation policy for different examinations sharing a room.
- Soft-objective weights and thresholds.
- DSatur search-node limits.
- Simulated Annealing parameters and random seed.

Configuration values shall be validated before execution and recorded with results. A room-sharing policy must be explicitly supplied or explicitly configured; the system shall not silently invent a physical separation rule. Missing or unverifiable required policy information must be reported explicitly.

### FR-05: Dataset and Cohort Statistics

The system shall display:

- Number of departments, academic years, cohorts, and sections.
- Number of students and section-size distribution.
- Number of examinations, rooms, time periods, and timeslots.
- Count and identifiers of zero-enrollment examinations, when present.
- Total student-examination enrollments.
- Number of conflict edges and conflict graph density.
- Room physical and usable capacity summaries.
- Number of timeslot definitions with overlapping actual intervals, where applicable.

## 3.2 Domain Preparation

### FR-06: Academic Structure and Cohort Derivation

The system shall model the hierarchy Department → Academic Year → Sections → Students.

It shall derive cohorts as `(department, academic_year)` pairs. Sections in the same cohort form a cohort group. Section counts per department and section sizes are input-dependent and shall not be hardcoded.

### FR-07: Enrollment Derivation

Student records shall be the single authoritative source of enrollment information. A student's cohort is derived from their section's `(department_id, academic_year)`. Under the official policy, a student may enroll only in examinations belonging to their own cohort; cross-cohort enrollment is rejected. Examination enrollment is derived from `Student.exam_ids`, never from a second editable examination roster.

The system shall derive:

- Student-to-examination and examination-to-student mappings from `Student.exam_ids`.
- Enrollment count for each examination, including zero when no student is enrolled.
- Section and cohort membership summaries and zero-enrollment examination reporting.
- Enrollment-policy validation results, including cross-cohort violations reported separately from structural errors.
- Conflict relationships and conflict edge weights.

### FR-08: Cohort Synchronization Preparation

The system shall treat each logical examination shared by a cohort as one scheduling unit. All sections belonging to the examination's cohort shall take the same logical examination at the same time. Enrollment counts and room requirements are derived from `Student.exam_ids`; cross-cohort enrollment follows the official policy in document 04. An examination with zero enrolled students retains an empty room-allocation set and is reported explicitly.

An examination shall have one timeslot assignment and room allocations covering all enrolled students across the cohort's sections (empty when enrollment is zero).

## 3.3 Problem Preparation and Conflict Graph

### FR-09: Problem Preparation and Indexes

The system shall prepare scheduling data structures, including:

- Derived cohorts, sections, and enrollments from authoritative records.
- Actual datetime intervals for every timeslot and examination duration, preserving resolved interval metadata for validation/export.
- Candidate timeslots per examination.
- Temporal compatibility information for student examination pairs.
- Room availability (explicit `available_intervals` window coverage) and usable-capacity indexes.
- TimePeriod reference-immutability checks, official cross-cohort enrollment-policy checks, and zero-enrollment examination reporting.

### FR-10: Conflict Graph Construction

The system shall construct an undirected weighted conflict graph.

Each logical examination shall be represented by one vertex. Two examinations shall share an edge if at least one student is enrolled in both. The edge weight shall equal the number of shared students.

### FR-11: Graph and Temporal Information

The system shall calculate:

- Number of vertices and edges.
- Vertex degrees, maximum degree, and average degree.
- Graph density.
- Edge weights.
- Temporal incompatibility information needed to enforce overlapping-examination and two-hour-break constraints.

Temporal feasibility shall not be reduced to checking whether two examinations have the same timeslot identifier.

### FR-12: Graph Visualization

The system should provide a visualization of the examination conflict graph and related problem-preparation statistics.

## 3.4 Constraints and Room Allocation

### FR-13: Central Hard-Constraint Engine

The system shall implement hard constraints H1–H14 in a central feasibility component independent of presentation code and independently mirrored by the validator.

### FR-14: Temporal Feasibility

The system shall evaluate student examination overlap, minimum breaks, eligibility, and duration using actual calendar datetimes derived from dates and time periods.

It shall enforce:

- No overlapping examinations for any student.
- At least 120 minutes between chronologically consecutive examinations of each student.
- Duration fitting within the assigned timeslot.
- Examination timeslot eligibility.

### FR-15: Capacity and Shared-Room Feasibility

The system shall enforce that at every room and time, total occupancy across all allocations of all simultaneous examinations does not exceed that room's usable capacity. Occupancy must be evaluated over actual examination intervals, including partially overlapping timeslots and different examination durations.

It shall apply `usable_capacity = floor(physical_capacity * factor)` with configurable factor defaulting to `0.5`.

Rooms may host multiple sections and different examinations simultaneously subject to usable capacity and the configured room-sharing/separation policy. Blanket room exclusivity shall not be imposed. Different examinations sharing a room at overlapping intervals must be evaluated by the configurable policy abstraction; if the policy or required policy data is missing/unverifiable, the system must report that limitation explicitly rather than claiming validity or inventing separation rules. The exact separation distance/layout/integrity rules remain unresolved university policy.

### FR-16: Room Allocation Engine

The system shall provide a dedicated room allocation engine that:

1. Allocates every enrolled student of an examination to exactly one room for that examination.
2. Supports one or multiple rooms per examination.
3. Allows multiple sections to share a room and allows different examinations to share a room simultaneously when policies permit.
4. Respects room availability, usable capacity aggregated across simultaneous examinations over actual intervals, and the room-sharing policy.
5. Treats `available_intervals` as explicit actual datetime availability windows (`null` unrestricted, empty none, otherwise complete interval coverage by the union of windows); availability for an overlapping timeslot does not transfer, and the examination's complete interval must be covered.
6. Produces allocations consistent with the examination's timeslot assignment.
7. Supports deterministic behavior and restoration of allocation state during search.
8. Returns structured results, including explicit unverified/policy-unavailable outcomes when shared-room separation cannot be checked.

### FR-17: Candidate Feasibility Checking

The system shall provide deterministic candidate feasibility checks covering all applicable hard constraints, temporal intervals, room capacity, and room allocations. Scheduling and optimization code shall use this common definition.

## 3.5 Initial Timetable Generation

### FR-18: First-Fit

The system shall implement First-Fit as a deterministic baseline algorithm.

It shall:

1. Process examinations in stable input order.
2. Examine timeslots in chronological order of actual start datetime.
3. Check examination eligibility, duration, and student temporal constraints.
4. Request one or more feasible room allocations from the room allocation engine.
5. Assign the first feasible timeslot and room-allocation combination.
6. Stop and report an unsuccessful non-exhaustive search if an examination cannot be assigned.

First-Fit shall not perform backtracking. Its failure must not be reported as `INFEASIBLE`.

### FR-19: DSatur

The system shall implement room-aware DSatur.

It shall:

1. Select the unassigned examination with the highest saturation degree.
2. Break ties using the highest graph degree.
3. Break remaining ties using stable examination ID ordering.
4. Generate feasible timeslot candidates considering actual temporal constraints and room allocations.
5. Order candidates using incremental soft-objective cost, room suitability, chronological timeslot ordering, and stable room identifier ordering.
6. Use bounded backtracking when necessary.

### FR-20: Saturation Degree

Saturation degree shall be the number of distinct timeslots assigned to neighboring examinations:

\[
SD(v)=|\{Slot(u):u\in N(v),u\text{ assigned}\}|
\]

Edge weights shall not be summed when calculating saturation degree. Temporal incompatibility, including the two-hour break, must still be enforced through feasibility checks; its interaction with saturation-degree selection is an open design question tracked in document 12.

### FR-21: Bounded Backtracking and Search Outcomes

DSatur shall support configurable bounded backtracking.

It shall:

- Undo previous assignments, room allocations, occupancy records, and derived state when necessary.
- Explore alternative feasible timeslot and room-allocation candidates.
- Track search nodes and effort.
- Respect a configurable search limit.
- Report `SCHEDULED`, `INFEASIBLE`, or `SEARCH_LIMIT_REACHED` distinctly.

`INFEASIBLE` may only be reported when the complete relevant search space has been exhausted without finding a feasible timetable.

## 3.6 Timetable Optimization

### FR-22: Feasible Initial Solution

Simulated Annealing shall accept only an independently validated feasible initial timetable, normally produced by DSatur.

### FR-23: Neighborhood Operations

The optimizer shall support candidate moves that modify:

- The assigned timeslot of one examination.
- The room allocation of one examination in its current timeslot.
- The combination of rooms used by an examination.
- The timeslot assignments of examinations when a swap can be made feasible.

Candidate construction shall invoke the room allocation engine and preserve cohort synchronization and all other hard constraints.

### FR-24: Feasibility Preservation

The optimizer shall reject any candidate solution that violates a hard constraint. The objective function shall not be used to excuse or hide hard-constraint violations.

### FR-25: Acceptance Probability

For candidate cost difference:

\[
\Delta=C(S_{candidate})-C(S_{current})
\]

The optimizer shall:

- Always accept candidates with \(\Delta\leq0\).
- Accept candidates with \(\Delta>0\) with probability \(e^{-\Delta/T}\).

### FR-26: Cooling Schedule

The optimizer shall use a standard geometric cooling schedule:

\[
T_{next}=\alpha T_{current},\qquad 0<\alpha<1
\]

### FR-27: Best Solution Preservation

The optimizer shall maintain separate current and best feasible solutions. The best solution shall only be replaced by a better feasible solution, and the best solution shall not be mutated through shared state.

### FR-28: Optimization Configuration

The system shall support configurable:

- Initial temperature.
- Minimum temperature.
- Cooling rate.
- Iterations per temperature.
- Maximum iterations.
- Random seed.

Initial defaults:

| Parameter | Default |
|---|---:|
| Initial temperature | 100 |
| Minimum temperature | 0.1 |
| Cooling rate | 0.95 |
| Iterations per temperature | 500 |
| Maximum iterations | 50,000 |

### FR-29: Optimization History

The optimizer shall record:

- Iteration number.
- Current solution cost.
- Best-so-far cost.
- Temperature.
- Accepted moves.
- Rejected infeasible candidates.

## 3.7 Validation

### FR-30: Independent Validation

The system shall independently validate every generated and optimized complete timetable against H1–H14 using the original input, configuration/policies, and resulting timetable. Validation shall reconstruct actual intervals and room occupancy, and shall independently re-evaluate shared-room separation/integrity policy for different examinations sharing a room at overlapping times.

The validator shall not rely on assumptions, cached allocator state, or feasibility flags provided by First-Fit, DSatur, or Simulated Annealing. If required policy information is missing or cannot be verified, the validator must report the check as unverified/invalid rather than marking the timetable feasible.

### FR-31: Validation Report

The validator shall report:

- Feasibility status.
- Number of hard-constraint violations.
- Violation categories.
- Affected examination, student, section, cohort, room, and timeslot identifiers where applicable.
- Whether shared-room policy checks were successfully applied.

A timetable shall only be marked feasible when every hard constraint is satisfied.

## 3.8 Evaluation, Visualization, and Export

### FR-32: Soft-Objective Evaluation

The system shall calculate each soft objective S1–S5 and the combined objective cost:

\[
C(S)=w_f C_f + w_u C_u + w_r C_r + w_s C_s + w_c C_c
\]

Weights and thresholds shall be configurable, and all components and the combined cost shall be deterministic for identical inputs and configuration.

### FR-33: Algorithm Comparison

The system shall compare:

1. First-Fit.
2. DSatur with bounded backtracking.
3. DSatur + Simulated Annealing.

### FR-34: Performance Metrics

The system shall calculate and report the evaluation metrics defined in document 10, including hard-constraint violations, soft-objective cost, execution time, scheduled/unscheduled examinations, room utilization, cohort fairness, student gaps, rooms used, fragmentation, timeslots used, and search iterations/effort.

### FR-35: Repeated Experiments

The system shall support repeated Simulated Annealing experiments using different random seeds and report summary statistics including mean, minimum, maximum, and standard deviation of final costs and mean execution time.

### FR-36: Visualization

The system should provide timetable views, room allocation views, validation reports, charts, algorithm comparison tables, and optimization progress displays. The UI must distinguish current Simulated Annealing cost from best-so-far cost.

### FR-37: Export

The system shall support timetable and evaluation-result exports in JSON and CSV formats. Exports shall include configuration, policy values/status, and resolved timeslot/period intervals needed to interpret the timetable reproducibly; exported schedules remain subject to validation and policy-status reporting.
