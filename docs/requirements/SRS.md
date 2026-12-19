# Software Requirements Specification (SRS)

# University Examination Timetabling and Optimization System

**Version:** 2.0
**Status:** Updated Design Baseline
**Date:** December 19, 2026
**Project Type:** Academic Software Engineering / Algorithm Design Project

---

# 1. Introduction

## 1.1 Purpose

The purpose of this project is to design and implement a software system that automatically generates and optimizes university examination timetables.

Manual examination scheduling is challenging because universities must coordinate departments, academic years, sections, cohorts, students, examinations, rooms, and examination periods while satisfying institutional policies and avoiding student conflicts.

The system models the problem using a cohort-based academic structure, a weighted examination conflict graph, actual calendar time intervals, dedicated room allocation, and resource-constrained scheduling constraints. First-Fit provides a deterministic baseline, room-aware and temporal-aware DSatur with bounded backtracking generates initial timetables, and Simulated Annealing improves a feasible timetable without violating hard constraints.

Normative detailed design is maintained in `docs/design/`. This SRS summarizes the requirements baseline and must remain consistent with those documents.

## 1.2 Project Objectives

1. Automatically generate complete, feasible examination timetables.
2. Model departments, academic years, sections, cohorts, students, examinations, rooms, time periods, and timeslots.
3. Construct a weighted conflict graph and temporal compatibility information from student enrollment.
4. Implement First-Fit as a deterministic baseline.
5. Implement room-aware, temporal-aware DSatur with bounded backtracking for initial scheduling.
6. Implement Simulated Annealing to improve timetable quality.
7. Enforce all hard constraints H1–H14.
8. Independently validate generated and optimized timetables.
9. Evaluate all soft objectives S1–S5 and combined objective C(S).
10. Provide an interactive interface for configuration, visualization, and export.
11. Measure algorithm performance, search effort, and reproducibility.

## 1.3 Scope

The initial version supports:

- Multiple departments, academic years, sections, and cohorts.
- Students belonging to exactly one section, with enrollment derived from `Student.exam_ids`.
- Cohort synchronization of common logical examinations across all sections of the cohort.
- Proposed initial enrollment policy pending university approval: students normally enroll only in examinations belonging to their section-derived cohort; cross-cohort enrollment is rejected by default unless an approved exception exists.
- Multiple examinations, rooms, time periods, and timeslots.
- Examination durations, eligibility restrictions, and room availability restrictions using explicit timeslot permissions with actual-interval checks.
- Actual datetime intervals derived from dates and periods, including skipped dates and overlapping timeslot definitions.
- Referenced TimePeriod immutability (recommended initial design) and resolved interval export for historical reproducibility.
- Minimum two-hour break between each student's chronologically consecutive examinations.
- Configurable usable room capacity using `floor(physical_capacity * factor)` with default factor `0.5`.
- Total room occupancy sharing across simultaneous examinations.
- Single-room and multi-room examination allocations with student-level allocation.
- Different sections and different examinations sharing rooms subject to usable capacity and room-sharing/separation policy.
- Conflict graph construction and problem preparation.
- First-Fit, DSatur with bounded backtracking, and Simulated Annealing.
- Independent validation, evaluation, visualization, and JSON/CSV export.

### Out of Scope

The following are excluded from the initial version:

- Automatic student enrollment management or integration with student information systems.
- User authentication and role-based access control.
- Distributed scheduling, real-time collaboration, or cloud-based optimization.
- Machine-learning-based scheduling.
- Automated discovery of university policies.
- Arbitrary examination start times within a timeslot.
- External optimization libraries replacing required algorithm implementations.
- A database, separate backend API, microservices, or distributed infrastructure.
- A React/TypeScript + FastAPI interface in the initial version.

## 1.4 Definitions and Terminology

| Term | Definition |
|---|---|
| Department | Academic organizational unit containing sections/cohorts |
| Academic year | Year grouping within a department |
| Section | Student group within a department and academic year |
| Cohort | Derived pair `(department, academic_year)` |
| Student | Individual belonging to exactly one section and enrolled in examinations |
| Examination | Logical assessment shared by a cohort and scheduled once |
| Enrollment | Student-to-examination relationship from student records (`Student.exam_ids`); authoritative and never independently edited inside examinations |
| Room | Physical examination location with physical capacity and explicit timeslot availability permissions |
| Room availability | Explicit permitted timeslot IDs (`null` all, empty none, otherwise assigned timeslot must be included); overlapping timeslots do not transfer permission; actual intervals determine coverage and occupancy |
| Physical capacity | Raw room capacity before policy adjustment |
| Usable capacity | `floor(physical_capacity * factor)`, default factor `0.5`, applied to total occupancy over actual intervals |
| TimePeriod | Named time-of-day window with start/end times; immutable once referenced (recommended initial design) |
| Timeslot | Dated opportunity referencing a TimePeriod, mapped to actual start/end datetimes |
| Cross-cohort enrollment | Proposed policy requiring university approval: normally enroll only in examinations of the student's section-derived cohort; reject exceptions unless explicitly approved |
| Room allocation | Room plus set of enrolled students assigned to that room for an exam |
| Conflict | Two examinations sharing at least one student |
| Conflict graph | Weighted undirected graph of examination conflicts |
| Saturation degree | Number of distinct timeslots assigned to neighboring examinations |
| Hard constraint | Mandatory condition H1–H14 |
| Soft objective | Configurable preference S1–S5 contributing to C(S) |
| Feasible timetable | Complete timetable satisfying all hard constraints |
| Objective function | `C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc` |
| Neighborhood | Candidate solutions reachable through permitted modifications |
| `SCHEDULED` | Complete feasible timetable found |
| `INFEASIBLE` | Exhaustive search proved no feasible timetable exists |
| `SEARCH_LIMIT_REACHED` | Search stopped without proving feasibility or infeasibility |

---

# 2. Overall System Description

## 2.1 Product Perspective

The system is a standalone examination timetabling and optimization application with an interactive Streamlit interface and a scheduling engine independent of the presentation layer. The core engine must be reusable through a future interface such as React with FastAPI without rewriting algorithms.

## 2.2 Users

- University scheduling personnel.
- Academic staff and evaluators.
- Developers maintaining and extending the system.

Users are not required to understand graph theory or optimization internals, but policy assumptions and statuses must be visible.

## 2.3 Operating Environment

| Component | Technology |
|---|---|
| Programming language | Python 3 |
| User interface | Streamlit |
| Data models and validation | Pydantic |
| Testing | pytest |
| Visualization | Plotly |
| Data analysis | pandas and NumPy where useful |
| Dependency management | uv |
| Version control | Git |
| Input format | JSON |
| Output formats | JSON and CSV |

Versions must be pinned in project configuration and the lockfile maintained. The initial version does not require a database.

## 2.4 System Workflow

1. Upload a JSON dataset or select a sample.
2. Validate data and references.
3. Derive cohorts, sections, enrollment mappings, and problem-preparation data.
4. Display dataset and cohort statistics.
5. Configure usable capacity, room-sharing policy, objective weights/thresholds, search parameters, and SA settings.
6. Run First-Fit or DSatur with room allocation.
7. Report scheduling status and independently validate the timetable.
8. If DSatur produces a feasible timetable, optionally run Simulated Annealing.
9. Independently validate the optimized timetable.
10. Evaluate soft objectives and metrics.
11. Visualize and export results.

## 2.5 Scheduling Outcomes

| Status | Meaning |
|---|---|
| `SCHEDULED` | Complete feasible timetable found |
| `INFEASIBLE` | Exhaustive search proved no feasible timetable exists |
| `SEARCH_LIMIT_REACHED` | Search stopped at a limit or non-exhaustive heuristic stopped without proof |

Input-validation and unexpected execution errors are reported separately (for example `INVALID_INPUT`, `ERROR`). A First-Fit dead end or any non-exhaustive failure must not be reported as `INFEASIBLE`. Missing/unverifiable room-sharing policy is reported explicitly as a configuration/policy limitation, not as proven infeasibility.

## 2.6 Important Assumptions

- Student enrollment records are the single authoritative source of enrollment; examination enrollment is derived from `Student.exam_ids`.
- Each student belongs to exactly one section. Each section belongs to one department and one academic year.
- Cohorts are derived as `(department, academic_year)` and are not independently editable.
- All sections belonging to an examination's cohort take the same logical examination simultaneously; no section-specific timeslot is permitted.
- Under the proposed cross-cohort enrollment policy (pending approval), students normally enroll only in examinations of their section-derived cohort; cross-cohort enrollments are rejected by default unless an explicit approved exception exists and are reported separately from structural errors.
- Each logical examination has one timeslot assignment and may have multiple room allocations.
- Every enrolled student is allocated to exactly one room per examination.
- Rooms may host multiple sections and different examinations simultaneously subject to usable capacity and configured sharing policy; blanket room exclusivity does not apply.
- Room usable capacity is `floor(physical_capacity * factor)` with configurable default factor `0.5` and applies to total room occupancy across simultaneous examinations over actual intervals.
- Timeslots map to actual intervals, dates may skip days, and overlapping timeslot definitions are allowed and evaluated by actual intervals.
- Referenced TimePeriods are immutable in the recommended initial design; changing a period interval requires a new TimePeriod ID, and exports preserve resolved interval metadata.
- `available_timeslot_ids` defines explicit scheduling permission; availability in an overlapping timeslot does not transfer to the assigned timeslot, and actual intervals govern overlap/occupancy/validation.
- An examination starts at the period start and must fit inside the period.
- Hard constraints H1–H14 are mandatory; soft objectives never override them.
- The exact room-sharing separation/integrity policy is unspecified and remains an unresolved university policy; missing/unverifiable policy information must be reported explicitly and never replaced with an invented rule.
- One dataset is processed at a time; no database/API is required initially.

---

# 3. System Architecture

## 3.1 Architectural Components

```mermaid
flowchart TD
    UI[Streamlit UI] --> Services[Application Services]
    Services --> Domain[Domain Models and Policies]
    Services --> Data[Data Loading, Validation, Export, Synthetic]
    Services --> Prep[Problem Preparation]
    Services --> Sched[Scheduling Orchestration and Algorithms]
    Services --> Opt[Optimization Engine]
    Services --> Eval[Evaluation and Reporting]
    Services --> Val[Independent Validator]
    Services --> Infra[Infrastructure Configuration]
    Prep --> Domain
    Prep --> Graph[Conflict Graph and Metrics]
    Sched --> Constraints[Constraint and Feasibility Engine]
    Sched --> Alloc[Room Allocation Engine]
    Sched --> Algorithms[First-Fit, DSatur, Search]
    Opt --> Constraints
    Opt --> Alloc
    Opt --> Objective[Objective C]
    Opt --> Acceptance[Neighborhood and Acceptance]
    Val --> Domain
    Val --> Data
    Val --> Policies[Room-Sharing and Capacity Policies]
    Eval --> Val
    Eval --> Objective
    Graph --> Domain
    Constraints --> Domain
    Alloc --> Domain
```

Detailed architecture, module boundaries, and agreed package organization are in `docs/design/07-system-architecture-and-ui.md`. JSON/CSV dataset serialization and export belong to `data/exporter.py`; `infrastructure/configuration.py` handles technical configuration only.

Package responsibilities follow the agreed organization under `src/scheduler/`: `domain` (entities, timetable/solution models, enums, policy abstractions); `data` (loading, validation, export, synthetic data); `preparation` (enrollment/cohort indexes, room requirements, scheduling-ready problem construction); `graph` (weighted conflict graph and metrics); `constraints` (central H1–H14 feasibility during search); `allocation` (reusable student-level room allocation and shared-room occupancy); `algorithms` (First-Fit/DSatur strategies); `scheduling` (orchestration, state, candidates); `optimization` (SA, objective, neighborhood, acceptance); `validation` (independent final verification); `evaluation` (metrics, fairness, reporting); `services` (application coordination); `infrastructure` (technical configuration); `ui` (Streamlit navigation/components).

## 3.2 Architectural Rules

1. Core algorithms must not import Streamlit or depend on presentation components.
2. Domain models and data handling must not depend on UI components.
3. Data loading/validation/export, problem preparation, graph construction, constraints, room allocation, scheduling, optimization, validation, and evaluation have separate responsibilities; avoid duplicate modules or unnecessary abstractions.
4. Hard constraints are defined in one central constraint/feasibility engine for scheduling decisions and independently mirrored by the validator; the validator must not trust algorithm feasibility flags or cached allocator state.
5. Room allocation is a dedicated reusable engine used by scheduling and optimization; First-Fit, DSatur, and Simulated Annealing must not independently implement room allocation.
6. The independent validator must verify completed schedules from original input/config/policies and report missing/unverifiable shared-room policy explicitly.
7. JSON/CSV serialization and export belong to `data/exporter.py`; `infrastructure/` remains focused on technical configuration.
8. Randomized algorithms must support explicit seeds and deterministic tie-breaking where practical.
9. Algorithms and feasibility checks must use actual datetime intervals for overlap, breaks, availability coverage, and occupancy; timeslot IDs alone are insufficient.

---

# 4. Functional Requirements

## 4.1 Input and Configuration

- **FR-01:** Upload JSON datasets containing departments, sections, students, examinations, rooms, time periods, and timeslots.
- **FR-02:** Validate structure, types, duplicate IDs, list uniqueness, and references; accept overlapping timeslots and non-contiguous dates. Distinguish structural errors (malformed input, invalid references) from semantic policy/scheduling issues: proposed cross-cohort enrollment violations, attempts to change referenced TimePeriod intervals while reusing the ID, no eligible timeslot, zero usable capacity, and missing/unverifiable room-sharing policy. Keep proposed/unconfigured policy status visible.
- **FR-03:** Provide at least one synthetic sample dataset.
- **FR-04:** Support configuration of usable-capacity factor (default `0.5`), room-sharing/separation policy and policy status, soft-objective weights/thresholds, DSatur search limits, and SA parameters/seed; reject invalid configuration; do not silently invent policy values.
- **FR-05:** Display dataset, department, cohort, section, room, room-capacity, availability-limit, and conflict statistics.

## 4.2 Domain Preparation

- **FR-06:** Model Department → Academic Year → Sections → Students and derive cohorts as `(department, academic_year)`; a student belongs to exactly one section and every section belongs to exactly one department and academic year; do not hardcode section counts/sizes.
- **FR-07:** Derive enrollment mappings, enrollment counts, and section/cohort summaries from `Student.exam_ids` only. Check proposed cross-cohort enrollment policy: compare each student's section-derived cohort against each examination's cohort, reject/report mismatches as semantic enrollment-policy violations by default (pending approval), and distinguish them from structural reference errors.
- **FR-08:** Treat each logical cohort examination as one scheduling unit taken simultaneously by all sections of its cohort; derive examination enrollment from student records and support one or more room allocations covering all enrolled students.

## 4.3 Problem Preparation and Conflict Graph

- **FR-09:** Prepare actual datetime intervals, candidate timeslots, temporal compatibility data, room-capacity/availability indexes, and resolved interval metadata for validation/export; referenced TimePeriods must remain immutable after Timeslot reference.
- **FR-10:** Construct an undirected weighted conflict graph with one vertex per logical examination and an edge between examinations sharing at least one student; edge weight equals shared student count.
- **FR-11:** Compute graph statistics and temporal incompatibility information; do not reduce temporal feasibility to timeslot ID checks.
- **FR-12:** Provide conflict graph visualization data/views.

## 4.4 Constraints and Room Allocation

- **FR-13:** Implement hard constraints H1–H14 in a central feasibility engine.
- **FR-14:** Enforce no overlapping student examinations, minimum 120-minute break between chronologically consecutive examinations, duration fit, and examination eligibility using actual datetimes.
- **FR-15:** Enforce usable capacity `floor(physical_capacity * factor)` for total room occupancy across all simultaneous examinations over actual overlapping intervals; allow shared rooms subject to configured policy; do not impose blanket room exclusivity. Different examinations sharing a room require configured separation/integrity policy; missing/unverifiable policy is reported explicitly and never assumed valid. Room availability uses explicit permitted timeslot semantics (null all, empty none, else assigned timeslot must be included); overlapping timeslots do not transfer availability, and availability covers the complete examination interval.
- **FR-16:** Provide a dedicated reusable room allocation engine supporting one or multiple rooms per examination, student-level allocation covering every enrolled student exactly once, section sharing, shared-room policy evaluation, explicit availability semantics and actual-interval occupancy, deterministic behavior, explicit policy-unavailable outcomes, and state rollback.
- **FR-17:** Provide deterministic candidate feasibility checking shared by algorithms and optimization using centralized H1–H14 definitions, actual datetimes, and policy interfaces.

## 4.5 Initial Timetable Generation

- **FR-18:** Implement deterministic First-Fit with stable exam ordering, chronological timeslots, room allocation, and no backtracking; failure is not `INFEASIBLE`.
- **FR-19:** Implement room-aware, temporal-aware DSatur with highest saturation-degree selection, graph-degree tie-break, stable ID tie-break, candidate ordering, and bounded backtracking.
- **FR-20:** Define saturation degree as the number of distinct neighboring timeslots, not summed edge weights; enforce temporal constraints through feasibility checks.
- **FR-21:** Support configurable bounded backtracking, complete state restoration, search-node tracking, and distinct `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED` outcomes.

## 4.6 Timetable Optimization

- **FR-22:** Accept only independently validated feasible initial solutions for Simulated Annealing.
- **FR-23:** Support moves including timeslot changes, room reallocation, room combination changes, and feasible examination swaps.
- **FR-24:** Reject every hard-constraint-violating candidate.
- **FR-25:** Accept better candidates always and worse feasible candidates with probability `exp(-Δ/T)`.
- **FR-26:** Use geometric cooling `T_next = α * T_current` with `0 < α < 1`.
- **FR-27:** Maintain separate current and best feasible solutions; never lose the best solution.
- **FR-28:** Support configurable initial temperature, minimum temperature, cooling rate, iterations per temperature, maximum iterations, and seed; initial defaults are 100, 0.1, 0.95, 500, and 50,000.
- **FR-29:** Record optimization history including iteration, current cost, best cost, temperature, accepted moves, and rejected infeasible candidates.

## 4.7 Validation

- **FR-30:** Independently validate every generated and optimized timetable against H1–H14 using original input, configuration/policies, and resulting timetable. Reconstruct actual intervals/occupancy; independently re-evaluate sharing policy for different examinations sharing a room at overlapping times; report missing/unverifiable policy status explicitly.
- **FR-31:** Report feasibility status, violation count, violation categories, affected identifiers, and policy-check status, including explicitly unverified sharing-policy checks.

## 4.8 Evaluation, Visualization, and Export

- **FR-32:** Evaluate S1–S5 components and combined `C(S)` deterministically with configurable weights/thresholds.
- **FR-33:** Compare First-Fit, DSatur, and DSatur + Simulated Annealing.
- **FR-34:** Compute and report all evaluation metrics defined in section 10.
- **FR-35:** Run repeated SA experiments across seeds and report summary statistics, including failures.
- **FR-36:** Provide timetable, allocation, validation, comparison, and optimization visualizations; distinguish current SA cost from best-so-far cost.
- **FR-37:** Export timetable and evaluation results in JSON and CSV using `data/exporter.py`, including configuration/policy metadata, policy status, and resolved timeslot/period intervals needed for reproducible interpretation.

---

# 5. Data Model and Input Specification

The canonical entity definitions, JSON input example, validation rules, and derived data are specified in `docs/design/04-data-model-and-input-specification.md`.

## 5.1 Entities

| Entity | Key Attributes |
|---|---|
| Department | `id`, `name` |
| Section | `id`, `name`, `department_id`, `academic_year` |
| Student | `id`, `name`, `section_id`, `exam_ids` |
| Examination | `id`, `name`, `department_id`, `academic_year`, `duration_minutes`, `eligible_timeslot_ids` |
| Room | `id`, `name`, `physical_capacity`, `available_timeslot_ids` |
| TimePeriod | `id`, `name`, `start_time`, `end_time` |
| Timeslot | `id`, `date`, `period_id` |
| Cohort (derived) | `department_id`, `academic_year`, `section_ids` |

## 5.2 Semantics

- Students belong to exactly one existing section; sections belong to one department and academic year; student records (`Student.exam_ids`) are the enrollment source of truth.
- Cohorts are derived from `(department_id, academic_year)`; cohort membership is not independently editable; section sizes derive from students and are not hardcoded.
- Logical examinations belong to exactly one cohort and are scheduled once for all sections of that cohort; enrollment is derived from student records.
- Cross-cohort enrollment is governed by the proposed initial policy (pending approval): reject by default unless an explicit approved exception exists; report as a semantic enrollment-policy violation rather than a structural reference error.
- Null eligibility means all permitted; empty means none permitted. Room availability uses `available_timeslot_ids` explicit permission (`null` all, empty none, otherwise assigned timeslot must be included); availability does not transfer from an overlapping timeslot.
- Timeslots map to actual datetimes; dates may skip; overlapping timeslot definitions are allowed. Referenced TimePeriod intervals cannot change; a changed interval requires a new TimePeriod ID.
- Room availability must cover the complete examination interval, and actual datetime intervals govern overlap, occupancy, capacity, and validation.
- Usable capacity is derived from physical capacity and configured factor; it is not independently editable.
- A solution assigns each examination one timeslot and a list of room allocations with student identifiers; every enrolled student appears exactly once across rooms for that examination.

## 5.3 Validation

Structural validation rejects missing required fields, invalid types, duplicate IDs within entity types and list fields, invalid references, students without valid sections, invalid enrollment references, invalid durations/capacities, invalid period times, and invalid dates/times. Overlapping timeslots and non-contiguous dates must be accepted.

Semantic validation is reported separately for: proposed cross-cohort enrollment-policy violations; a referenced TimePeriod interval change attempt classified as a semantic immutability violation with a new TimePeriod ID required; examination eligibility/duration restrictions leaving no eligible timeslot; zero usable capacity; and missing/unverifiable room-sharing policy when different examinations would share a room. Semantic violations must not be presented as malformed structural input.

---

# 6. Scheduling Constraints and Objective

## 6.1 Hard Constraints

| ID | Constraint |
|---|---|
| H1 | Every logical examination is scheduled exactly once with one timeslot. |
| H2 | All sections belonging to the same examination cohort take their common logical examination simultaneously; one scheduling assignment per logical examination, no section-specific timeslot. |
| H3 | No student has overlapping examinations in actual time. |
| H4 | Every student has at least 120 minutes between chronologically consecutive examinations: `Start(j) - End(i) >= 120`, using actual datetimes. |
| H5 | Every enrolled student of a scheduled examination is allocated to a room for that examination. |
| H6 | Total room occupancy at any time across all simultaneous allocations does not exceed `usable_capacity = floor(physical_capacity * factor)`, default factor `0.5`; occupancy is aggregated over actual overlapping intervals across exams/sections/durations. |
| H7 | Different logical examinations sharing a room at overlapping intervals must satisfy the configured physical separation/integrity policy; missing/unverifiable policy is reported explicitly, no blanket exclusivity, and no invented separation rule. |
| H8 | Allocated rooms are permitted for the assigned timeslot (`available_timeslot_ids`: null all, empty none, else must include assigned timeslot); overlapping timeslots do not transfer availability, and availability covers the complete examination interval. |
| H9 | Examination duration fits within the assigned timeslot's period. |
| H10 | Assigned timeslot satisfies examination eligibility. |
| H11 | No student is allocated to more than one room for the same examination. |
| H12 | No partial assignment; a feasible result is complete for all exams, students, and room allocations. |
| H13 | All input and solution entity references are valid. |
| H14 | Room allocations are consistent with examination assignments: correct timeslot, enrolled students only, no orphan allocations, full coverage, availability covering the complete interval. |

H5 and H11 together enforce exactly one room allocation per enrolled student per examination. H6 and H8 use actual intervals for occupancy/coverage; H7 delegates separation/integrity to the configurable policy interface and requires explicit reporting when policy cannot be verified. The centralized constraint engine applies H1–H14 during search; the independent validator rechecks them from original input/policies without trusting algorithm flags or cached allocation state.

## 6.2 Soft Objectives

\[
C(S)=w_f C_f + w_u C_u + w_r C_r + w_s C_s + w_c C_c
\]

| ID | Component | Description |
|---|---|---|
| S1 | `Cf` | Round-based cohort fairness; soft, not absolute equality; accounts for differing final exam counts; not a simplistic absolute-difference penalty |
| S2 | `Cu` | Room utilization against usable capacity across room-time usage |
| S3 | `Cr` | Minimize unnecessary room fragmentation and unnecessary splitting across rooms |
| S4 | `Cs` | Student examination convenience preferences with configurable thresholds |
| S5 | `Cc` | Timetable compactness, such as timeslots/days/span used |

Weights and thresholds are configurable and recorded with results. The numeric default weights are not fixed by this baseline. Hard constraints are validated separately and never included as soft penalties. Exact fairness formalization and open policy details are tracked in `docs/design/12-risks-limitations-and-future-work.md`.

---

# 7. Algorithm Specifications

Detailed specifications are in `docs/design/06-algorithm-specifications.md`.

## 7.1 Conflict Graph and Preparation

Weighted undirected graph with logical examinations as vertices and shared-student conflicts as weighted edges. Temporal overlap and two-hour break feasibility use actual datetime intervals, not timeslot IDs alone. Conflict construction complexity is approximately `O(sum(k_s^2))` over students; adjacency storage is `O(V + E)`. Temporal and candidate indexes add preprocessing cost.

## 7.2 First-Fit

Processes examinations in stable input order, visits timeslots chronologically by actual start, checks eligibility, duration, student temporal constraints, and room allocation through the reusable room allocation engine (including availability, aggregate occupancy over actual intervals, and shared-room policy). No backtracking. Greedy failure is a non-exhaustive failure and must be reported under `SEARCH_LIMIT_REACHED` with a non-proof reason (never `INFEASIBLE`); missing/unverifiable sharing policy is reported explicitly.

## 7.3 DSatur with Bounded Backtracking

Selects unassigned exam with highest saturation degree (distinct neighbor timeslots), ties by highest graph degree, then stable exam ID. Generates complete timeslot and room-allocation candidates satisfying all hard constraints (including explicit availability, actual-interval occupancy, and configured shared-room policy) and orders candidates deterministically by incremental soft cost, room fit/fragmentation, chronological timeslot, and stable room ID. Uses bounded backtracking with complete restoration of assignments, room allocations, occupancy, and derived state. Reports `SCHEDULED`, `INFEASIBLE` (only on complete exhaustion without a search limit or missing-policy block), or `SEARCH_LIMIT_REACHED` (including non-exhaustive heuristic failure). Complexity is exponential in the worst case and must be measured.

## 7.4 Simulated Annealing

Starts from a validated feasible timetable, maintains separate current and best feasible solutions, and explores moves changing timeslots, room allocations, room combinations, and feasible swaps. Room moves use the reusable room allocation engine and enforce availability, actual-interval aggregate occupancy, and shared-room policy; missing/unverifiable policy candidates are rejected explicitly. Candidate generation uses isolated state and rejects any hard-constraint violation. Acceptance is `1` for `Δ <= 0` and `exp(-Δ/T)` for `Δ > 0`; cooling is geometric. Parameters are configurable with defaults in section 4.6; history is recorded; RNG is seeded for reproducibility. Feasible-only neighborhoods may limit reachable solutions; global optimality is not guaranteed.

---

# 8. User Interface Requirements

- **Dataset page:** JSON upload, sample selection, structural/semantic validation errors, dataset/cohort/section/room-capacity statistics, availability and policy-status inspection, referenced period status, entity inspection. Uploads are runtime artifacts in gitignored `data/uploads/`.
- **Configuration page:** usable-capacity factor, room-sharing policy configuration/verification status, objective weights/thresholds, First-Fit/DSatur selection, DSatur search limit, SA enablement and parameters/seed.
- **Results page:** scheduling status, timetable grouped by timeslot/cohort/section, multi-room allocations and student coverage, shared-room occupancy over actual intervals, independent validation report including policy-unverified status, initial/current/best/final objective costs, execution time, search effort, optimization history.
- **Evaluation page:** conflict graph/problem statistics, algorithm comparisons, repeated-seed statistics, objective components, room utilization, cohort fairness, student gaps, rooms used, fragmentation, timeslots used.
- **Export:** timetable and evaluation export in JSON and CSV including configuration/policy metadata and resolved timeslot/period intervals.
- **Clarity:** distinguish current SA cost from best-so-far cost; clearly display policy assumptions, proposed-policy status (cross-cohort enrollment), availability limitations, and unresolved room-sharing configuration.

---

# 9. Non-Functional Requirements

- **Correctness:** every feasible timetable satisfies H1–H14; independent validation rechecks from original input/policies; deterministic objective; actual-datetime temporal checks and availability coverage; aggregated usable-capacity checks over overlapping intervals; referenced TimePeriod immutability; semantic policy validation distinct from structural errors.
- **Modularity:** core engine independent of Streamlit; separate domain models/policies, data load/validate/export/synthetic, preparation/indexes, graph, constraints, room allocation, scheduling/algorithms, optimization, independent validation, evaluation/reporting, services, infrastructure configuration, and UI; validator independent of algorithms; room allocation reusable across algorithms; export duties in `data/exporter.py`.
- **Configurability:** usable-capacity factor, room-sharing policy, objective weights/thresholds, search limits, SA parameters, and seeds configurable; no hardcoded section counts/sizes/policies; missing/unverifiable policy reported explicitly.
- **Maintainability:** Python conventions, type annotations, documentation of complex algorithms, avoidance of duplication and speculative abstractions, single authoritative constraint definitions, no duplicate room-allocation implementations.
- **Performance:** support small/medium datasets; measurable runtime, memory where practical, search effort; appropriate indexes; no unsupported polynomial-time claims.
- **Reproducibility:** explicit seeds, deterministic tie-breaking, experiment records include dataset/config/policies/resolved intervals/seed/environment.
- **Reliability:** meaningful validation errors with structural/semantic classification; optimization failure preserves existing feasible timetable; distinct statuses; missing policy configuration explicitly reported; rollback correctness.
- **Testability:** unit and integration tests independent of UI; boundary tests for temporal, availability, capacity, cross-cohort policy, period immutability, and shared-room policy rules.
- **Usability:** understandable configuration, statuses, policy limitations, validation reports, and visualizations.
- **Security and data integrity:** treat uploads as untrusted, validate content, avoid unsafe execution/deserialization, use synthetic/anonymized examples.
- **Dependencies and scope:** declare dependencies in `pyproject.toml`, maintain lockfile, no external solver replacing core algorithms, no unnecessary database/API/microservices/ML; infrastructure focused on technical configuration; export in data layer.

---

# 10. Evaluation and Experimental Methodology

Detailed methodology is in `docs/design/10-evaluation-and-experimental-methodology.md`.

## 10.1 Algorithms Compared

1. First-Fit.
2. DSatur with bounded backtracking.
3. DSatur + Simulated Annealing.

All use the same datasets, constraints, policies, objective, and measurement procedure. Differences in search effort must be disclosed.

## 10.2 Metrics

| Metric | Meaning |
|---|---|
| Feasibility/status | Scheduling outcome and validation result |
| Hard-constraint violations | Count and categories of H1–H14 violations |
| Soft-objective cost and components | C(S) and S1–S5 values |
| Execution time | Runtime |
| Scheduled/unscheduled examinations | Completeness |
| Room utilization | Occupancy vs usable capacity |
| Cohort fairness | Round-based fairness measure |
| Student gaps | Break/gap characteristics |
| Rooms used | Number of used rooms |
| Fragmentation | Unnecessary room splitting |
| Timeslots used | Timetable compactness |
| Search iterations/nodes | Search effort |
| Improvement percentage | `(C_initial - C_final) / C_initial * 100`, undefined if initial cost is zero |

## 10.3 Procedure and Statistics

For each dataset: run First-Fit and DSatur, validate independently, record statuses/costs/time/effort; if DSatur is feasible run SA with at least ten distinct seeds, validate each result, record objective components and statistics. Report mean, minimum, maximum, standard deviation, mean execution time; retain failed/limited runs; do not report only the best run. Use synthetic datasets varying departments, cohorts, sections, variable section sizes, students, exams, rooms, capacities, periods, dates, overlapping timeslots, durations, availability, and sharing scenarios. Sensitivity analysis should vary objective weights, thresholds, capacity factor, search limits, SA parameters, and policy settings. Experiment records include dataset, algorithm, configuration, policies, seed, environment, status, costs, metrics, and effort.

---

# 11. Testing Requirements

Detailed tests and edge cases are in `docs/design/09-testing-and-acceptance-criteria.md`.

## 11.1 Unit Testing

Test input/domain models, cohort/section/enrollment derivation, proposed cross-cohort enrollment classification, referenced TimePeriod immutability, explicit room availability semantics and overlapping-timeslot non-transfer, usable-capacity floor calculation, problem preparation, conflict graph, temporal and occupancy feasibility over actual intervals, H1–H14 individually, room allocation (single/multi-room, shared rooms, aggregate capacity, policy permitted/denied/missing/unverifiable, rollback), First-Fit, DSatur (selection, saturation, temporal awareness, backtracking, statuses), objective S1–S5 and C(S), Simulated Annealing (moves through shared allocation engine, policy checks, acceptance, cooling, best preservation, reproducibility), independent validator (each constraint, reconstructed occupancy/policy, corruptions), evaluation metrics, and exports including resolved intervals/policy metadata.

## 11.2 Integration Testing

Test JSON loading through derivation; structural vs semantic validation; preparation and graph construction; First-Fit/DSatur with shared room allocation and independent validation; cohort-synchronized multi-section scenario; shared-room policy permitted/denied/missing scenarios; overlapping-timeslot availability; partial-overlap aggregate capacity; DSatur + SA with room moves and validation; optimization failure preserving a timetable; evaluation/reporting; export and reload with resolved intervals; period-change rejection and status distinctions (including First-Fit failure not reported as infeasible).

## 11.3 Required Edge Cases

1. No student conflicts.
2. All examinations mutually conflicting.
3. Multiple examinations sharing students.
4. Different examination durations.
5. Insufficient usable room capacity.
6. Room unavailable in a required timeslot.
7. Restricted examination eligibility.
8. No feasible room for an examination.
9. More mutually conflicting examinations than usable timeslots.
10. Valid timetable requiring backtracking.
11. Search limit reached before a solution.
12. Invalid enrollment references.
13. Cohort with multiple sections requiring one synchronized examination and combined room allocations.
14. Multi-room examination with every student in exactly one room.
15. Multiple sections sharing a room.
16. Different examinations sharing a room simultaneously within usable capacity and allowed policy.
17. Shared room violating separation policy.
18. Two-hour break of exactly 120 minutes accepted and 119 minutes rejected.
19. Overlapping timeslot definitions accepted; overlapping actual intervals rejected for shared students; non-contiguous dates accepted.
20. Student assigned to multiple rooms for one exam rejected; unallocated/partial assignment rejected.
21. Varying section counts/sizes not hardcoded to 50.
22. Usable capacity floor rounding and zero usable capacity.
23. Room availability and eligibility interaction.
24. Total occupancy violation across overlapping intervals.
25. First-Fit failure not reported as `INFEASIBLE`.
26. SA zero-cost initial solution, rejection of infeasible candidates, best preservation, identical-seed reproducibility.
27. Rollback leaving no leaked allocation/occupancy state.
28. Empty or malformed JSON.
29. Same logical examination across multiple sections assigned one timeslot with allocations covering every enrolled student once.
30. Two sections of different logical examinations (or cohorts) sharing a room at different or overlapping times; overlapping requires capacity/policy compliance.
31. Non-contiguous dates and overlapping timeslots; availability for one overlapping timeslot not transferred to another; partial-interval availability not treated as full coverage.
32. Cross-cohort enrollment flagged as semantic proposed-policy violation by default unless explicitly approved exception.
33. Referenced TimePeriod interval change rejected while retaining ID; new ID accepted; export preserves resolved interval metadata.
34. Shared-room policy denied, missing, and unverifiable cases reported explicitly; no blanket exclusivity and no invented separation rule.
35. Aggregate capacity violation across partially overlapping intervals detected; capacity exactly at limit accepted.
36. Validator occupancy reconstruction includes all sections/examinations at overlapping intervals, including multiple sections of the same logical exam.
37. Simulated Annealing room-reallocation/room-combination moves use shared allocation engine, reject infeasible candidates, and roll back correctly.
38. First-Fit/DSatur failure/search-limit versus proven `INFEASIBLE`; missing/unverifiable policy reported distinctly from proven infeasibility.
39. Empty examination enrollment/zero-enrollment handled explicitly without inventing capacity or allocation rules.
40. Validator does not trust feasibility flags, cached occupancy, or private allocation logic; re-evaluates sharing policy from configuration.

## 11.4 Acceptance Criteria

Accepted when valid datasets load; invalid datasets produce meaningful errors with structural/semantic classification; cohorts/enrollment derive correctly; proposed cross-cohort policy and period-immutability violations are reported appropriately; conflict graph matches verified examples; temporal, availability, and capacity constraints use actual datetimes, explicit timeslot permissions, and aggregate occupancy; shared-room policy abstraction handles permitted/denied/missing/unverifiable cases without blanket exclusivity; room allocation supports multi-room/shared-room/student coverage/rollback; First-Fit/DSatur statuses are honest; all H1–H14 are independently detected by the validator using reconstructed state; S1–S5/C(S) match verified calculations; SA preserves feasibility/best solution and reproducibility; comparisons and exports include resolved intervals/policy metadata; automated tests pass.

---

# 12. Risks, Limitations, and Open Decisions

Risks include combinatorial complexity, DSatur limitations with temporal/interval constraints, Simulated Annealing local/neighborhood limits, room allocation and shared-room complexity, time-model complexity, fairness/objective limitations, data quality, status honesty, and performance. Mitigations include centralized constraints, dedicated room allocation, bounded search, configuration, testing, and independent validation.

Open decisions and decision status (detail in `docs/design/12-risks-limitations-and-future-work.md` section 12.11):

- **Recommended initial decisions:** immutable referenced TimePeriods with resolved interval export; explicit `available_timeslot_ids` semantics with actual intervals; usable-capacity aggregation over actual overlapping intervals; dedicated reusable student-level allocation engine; configurable room-sharing policy abstraction with explicit missing/unverifiable reporting; centralized constraint engine plus independent validator; distinct statuses including non-exhaustive `SEARCH_LIMIT_REACHED`; package organization and `data/exporter.py` ownership of export.
- **Proposed policy requiring university approval:** reject cross-cohort enrollment by default unless an explicitly approved exception exists.
- **Unresolved university policy:** exact physical separation/integrity rules for different examinations sharing a room, including any distance/layout rules — unspecified; no numeric value may be invented.
- **Remaining open architectural/evaluation questions:** efficient aggregate occupancy representation; efficient two-hour break enforcement; DSatur adaptation to temporal intervals; integration of room allocation with backtracking; room-allocation moves in Simulated Annealing; exact cohort fairness formula and round definition; mapping bounded/search-limit failures and missing-policy blocks to statuses; partial-period availability policy; independent validator policy-data details; zero-enrollment examination semantics.

---

# 13. Implementation Roadmap

The detailed phase plan is in `docs/design/11-implementation-roadmap.md`.

1. Requirements and domain specification.
2. Domain models and tests.
3. Data loading and validation.
4. Preprocessing and indexes.
5. Weighted conflict graph.
6. Hard-constraint and temporal feasibility engine.
7. Room allocation engine.
8. First-Fit.
9. DSatur with bounded backtracking.
10. Simulated Annealing.
11. Independent validation and evaluation.
12. Streamlit integration and visualization.

Existing source modules from the earlier baseline must be migrated deliberately; implementation must proceed incrementally with tests at each phase.

---

# 14. AI-Assisted Development Requirements

- Implement one phase/task at a time; do not generate the entire application at once.
- Do not silently replace required algorithms with external solver libraries.
- Explain data structures, algorithmic behavior, complexity, and limitations before complex implementation.
- Include tests for each major component; do not claim correctness from successful execution alone.
- Avoid unnecessary frameworks, databases, microservices, and abstractions.
- Do not silently modify approved requirements; follow `AGENT.md` and the design documents.

---

# 15. Future Enhancements

Potential future work includes advanced room-sharing/layout policies, richer room allocation/fragmentation optimization, additional graph-coloring heuristics and metaheuristics (tabu search, genetic algorithms), additional soft objectives, more advanced neighborhoods/repair operators, benchmark integration, persistent history and approval workflows, student information system integration, React/TypeScript + FastAPI interface, and multi-user/distributed collaboration. These are not initial requirements.

---

# 16. Final Design Statement

The system will implement a cohort-based, resource-constrained examination timetabling solution using graph theory and metaheuristic optimization.

The initial pipeline will:

1. Validate datasets (structural and semantic policy errors) and derive cohorts, sections, and enrollment.
2. Prepare actual time intervals, room capacities/availability, resolved interval metadata, and the weighted conflict graph.
3. Generate an initial timetable using First-Fit or room-aware/temporal-aware DSatur with bounded backtracking, using the reusable room allocation engine and configured sharing policy.
4. Allocate enrolled students to one or more rooms per examination using actual-interval occupancy and availability rules.
5. Independently validate hard constraints H1–H14 by reconstructing intervals/occupancy and re-evaluating policy, reporting policy-unverified cases explicitly.
6. Improve a feasible DSatur timetable using Simulated Annealing without violating hard constraints.
7. Independently validate optimized timetables.
8. Evaluate S1–S5 and C(S), compare algorithms, and report metrics and repeated-seed statistics.
9. Visualize and export results with configuration, policy metadata, proposed-policy status, and resolved timeslot/period intervals.

Priority is placed on correctness, constraint integrity, reproducibility, modularity, honest status reporting, and measurable experimental results.
