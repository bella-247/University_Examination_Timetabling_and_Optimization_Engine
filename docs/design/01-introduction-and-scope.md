# 1. Introduction and Scope

## 1.1 Project Name

**University Examination Timetabling and Optimization System**

## 1.2 Purpose

The purpose of this project is to design and implement a system that automatically generates and optimizes university examination timetables.

Examination scheduling requires coordinating departments, academic years, sections, cohorts, students, examinations, rooms, and available examination periods while satisfying institutional restrictions and avoiding student conflicts.

The system models examination scheduling as a resource-constrained graph-coloring and scheduling problem over real calendar intervals. It uses graph-coloring heuristics and metaheuristic optimization to generate and improve timetables while independently validating all hard constraints.

## 1.3 Problem Statement

Manual examination scheduling becomes difficult as the number of examinations, cohorts, students, rooms, and examination periods increases.

The scheduling process must ensure that:

- Every logical examination is scheduled exactly once.
- All sections of the same cohort take their common examinations simultaneously.
- Students do not have overlapping examinations.
- Students have a minimum two-hour break between consecutive examinations.
- Every enrolled student is allocated to exactly one room for each examination.
- Multiple rooms may be required for a large examination.
- Multiple sections and multiple examinations may share a room when usable capacity and room-sharing policies permit it.
- Physical room capacity is not used directly as the occupancy limit; a configurable usable-capacity policy applies to total room occupancy.
- Examination durations fit their assigned timeslots.
- Room availability, examination eligibility, and entity references are respected.
- Timetable quality is measured using configurable soft objectives and improved without violating any hard constraint.

Finding a valid schedule is not sufficient by itself. The system must also distinguish a feasible timetable, a search that proved infeasibility, and a search that stopped before proving either outcome.

## 1.4 Project Objectives

1. Automatically generate complete, feasible university examination timetables.
2. Model departments, academic years, sections, cohorts, students, examinations, rooms, time periods, and timeslots.
3. Construct a weighted examination conflict graph and the required temporal compatibility information.
4. Implement dedicated room allocation for single-room and multi-room examinations with student-level room assignments.
5. Implement First-Fit as a deterministic baseline.
6. Implement room-aware DSatur with bounded backtracking for initial scheduling.
7. Implement Simulated Annealing to improve timetable quality while preserving feasibility.
8. Enforce hard constraints H1–H14 and independently validate every complete timetable.
9. Evaluate all five soft objectives S1–S5 and the combined objective C(S).
10. Measure and compare algorithm performance, effort, and reproducibility.
11. Provide an interactive interface for configuration, scheduling, evaluation, visualization, and export.
12. Produce reproducible experimental results and document all limitations.

## 1.5 Project Scope

The initial version supports:

- Multiple departments and academic years.
- Multiple sections per department and academic year, with input-dependent section sizes.
- Students belonging to exactly one section, with enrollment derived from student records.
- Cohorts derived as the pair `(department, academic_year)`.
- Cohort-wide synchronization of common logical examinations, with enrollment derived from student records.
- Official enrollment policy: students enroll only in examinations belonging to their own section-derived cohort; cross-cohort enrollment is rejected and reported as a semantic enrollment-policy violation.
- Explicit zero-enrollment handling: examinations with no enrolled students remain schedulable with empty room allocations and are reported explicitly in summaries, evaluation metrics, UI, and exports.
- Multiple examinations, rooms, time periods, and timeslots.
- Examination durations and examination-specific timeslot eligibility.
- Time periods and dated timeslots, including skipped dates and overlapping timeslot definitions evaluated using actual intervals.
- Referenced TimePeriods treated as immutable (recommended initial design), with changed intervals requiring new period IDs and exports preserving resolved intervals.
- Minimum two-hour break between each student's chronologically consecutive examinations.
- Physical room capacities and configurable usable capacity using `floor(physical_capacity * factor)` with default factor `0.5`.
- Total room occupancy tracking across simultaneously scheduled examinations.
- Single-room and multi-room examination allocations with one room allocation per enrolled student per examination.
- Different sections and different examinations sharing a room subject to usable capacity and the configured room-sharing/separation policy, including explicit reporting when policy information is missing or unverifiable.
- Room availability semantics based on explicit `available_intervals` datetime windows (`null` unrestricted, empty unavailable, otherwise their union must cover the complete examination interval), with actual-interval coverage, capacity, and validation checks; overlapping timeslots never transfer availability.
- Conflict graph construction and problem preparation.
- First-Fit, DSatur with bounded backtracking, and Simulated Annealing.
- Hard-constraint validation and soft-objective evaluation.
- Repeated experiments across random seeds and configurable parameters.
- Timetable visualization and JSON/CSV export.

## 1.6 Out of Scope

The initial version does not include:

- Automatic management of student enrollment or academic records.
- Integration with university student information systems.
- User authentication and role-based access control.
- Distributed scheduling, real-time collaboration, or cloud-based optimization.
- Machine-learning-based scheduling.
- Automatic discovery of university policies; policy values that are not specified must be explicitly configured.
- External optimization libraries replacing the required algorithm implementations.
- Arbitrary examination start times inside a timeslot.
- A database, separate backend API, microservices, or distributed infrastructure.
- A React/TypeScript + FastAPI interface; the architecture must preserve future compatibility without implementing it prematurely.

## 1.7 Definitions

| Term | Definition |
|---|---|
| Department | An academic organizational unit that owns sections and cohorts |
| Academic year | Positive integer year identifier grouping sections within a department, such as `2026` |
| Section | A student group within a department and academic year |
| Cohort | The pair `(department, academic_year)` containing all sections of that department and academic year |
| Student | An individual belonging to exactly one section and enrolled in examinations |
| Examination | A logical assessment that must be scheduled once for its cohort |
| Enrollment | The relationship between a student and an examination, derived from student records |
| Room | A physical examination location with a physical capacity and availability restrictions |
| Physical capacity | The raw capacity of a room before applying the usable-capacity policy |
| Usable capacity | `floor(physical_capacity * factor)`, with configurable factor defaulting to `0.5`; the occupancy limit for a room at a given time |
| TimePeriod | A named time-of-day window with a start time and end time; immutable once referenced by a Timeslot (recommended design) |
| Timeslot | A dated examination opportunity defined by a date and a TimePeriod reference, mapped to actual start and end datetimes |
| Cross-cohort enrollment | Official policy: a student may enroll only in examinations of their section-derived cohort; cross-cohort enrollment is rejected and reported as a semantic enrollment-policy violation (no exception toggle) |
| Room availability | Explicit `available_intervals` datetime windows (`null` unrestricted, empty unavailable) whose union must cover the complete examination interval; actual datetime intervals determine coverage, overlap, and aggregate occupancy |
| Room allocation | An assignment of enrolled students of an examination to a room |
| Conflict | Two examinations sharing at least one student |
| Conflict graph | A weighted undirected graph representing examination conflicts |
| Vertex | A graph node representing one logical examination |
| Edge | A connection between two conflicting examinations |
| Edge weight | Number of students shared by two examinations |
| Saturation degree | Number of distinct timeslots assigned to neighboring examinations |
| Hard constraint | A mandatory condition every feasible timetable must satisfy (H1–H14) |
| Soft objective | A scheduling preference contributing to timetable quality (S1–S5) |
| Feasible timetable | A complete timetable satisfying every hard constraint |
| Objective function | `C(S)` measuring timetable quality from the five soft objectives |
| Neighborhood | Candidate solutions reachable through permitted modifications |
| Round-based fairness | A soft fairness policy that evaluates allocation across scheduling rounds without requiring absolute equality between cohorts |
| SCHEDULED | A complete feasible timetable was found |
| INFEASIBLE | Exhaustive search established that no feasible timetable exists |
| SEARCH_LIMIT_REACHED | Search stopped at a configured limit without proving feasibility or infeasibility |

## 1.8 Project Success

The project will be considered successful when it can:

- Load and validate supported datasets containing departments, sections, students, examinations, rooms, time periods, and timeslots.
- Derive cohorts and enrollment relationships correctly from authoritative input.
- Construct the correct conflict graph and temporal feasibility information.
- Generate complete feasible timetables using First-Fit and DSatur-based construction.
- Allocate students to single or multiple rooms while respecting usable capacity and room-sharing policies.
- Respect cohort synchronization and the two-hour minimum break hard constraint.
- Improve feasible timetables using Simulated Annealing without violating hard constraints.
- Independently detect hard-constraint violations, including violations across shared room allocations and actual datetime intervals.
- Compare algorithms using the defined metrics and repeated experiments.
- Present and export scheduling results with clear status reporting.

## 1.9 Scope and Policy Notes

The exact physical separation and integrity policy for different examinations sharing a room is not yet specified. It must remain a configurable policy and is tracked as an unresolved decision in `12-risks-limitations-and-future-work.md`; missing/unverifiable policy information must be reported explicitly without inventing rules or silently imposing blanket exclusivity.

The official enrollment policy rejects cross-cohort enrollment and classifies such violations as semantic enrollment-policy errors rather than structural reference errors. No exception toggle is provided unless separately approved in the future; legacy exception settings are ignored when reconciling configuration. Zero-enrollment examinations are not validation errors, remain schedulable without room allocations, and must be reported explicitly rather than silently treated as having invented capacity or allocations.

Treating referenced TimePeriods as immutable (and exporting resolved intervals) is a recommended initial design decision. Room availability uses explicit `available_intervals` datetime windows whose union must cover the complete examination interval, as documented in documents 04 and 05.

Section student counts are determined from input data and must not be hardcoded. Room usable capacity, objective weights and thresholds, search limits, and Simulated Annealing parameters must be configurable and recorded with experimental results.
