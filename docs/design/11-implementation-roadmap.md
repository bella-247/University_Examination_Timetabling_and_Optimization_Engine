# 11. Implementation Roadmap

## 11.1 Development Strategy

The system shall be implemented incrementally across twelve phases. Each phase must produce a working, testable increment before the next major phase begins.

The project prioritizes algorithmic correctness, constraint integrity, and reproducible evaluation before interface polish. Existing source files that implement the earlier one-room/non-overlapping-timeslot baseline must be migrated deliberately rather than extended with conflicting assumptions.

Implementation status: phases 1–12 have been implemented and verified with unit/integration tests, direct H1–H14 validator tests (including H2 cohort-index checks), the official enrollment policy, explicit zero-enrollment reporting, deterministic small/medium/large benchmark datasets and targeted scenarios, ten-seed benchmark statistics, sensitivity analysis, profiling-guided performance optimization, and the Streamlit application. UI enhancements for cohort/section membership visibility, referenced-period status, per-room occupancy timelines, and cohort/section-grouped timetable views are implemented; deferred polish (sample-dataset gallery, graphical conflict graph, dedicated per-metric charts) remains documented in documents 07 and 12.

## Phase 1: Requirements and Domain Specification

### Tasks

- Reconcile and approve the requirements baseline in `docs/design/`, `docs/requirements/SRS.md`, and `README.md`.
- Finalize definitions of academic structure, cohorts, sections, examinations, rooms, time periods, and timeslots.
- Define H1–H14 and S1–S5, configuration boundaries, statuses, and input/output contracts.
- Record unresolved policies, including the concrete room-sharing separation policy and institutional acceptance of the fairness formula/default objective weights; distinguish recommended design decisions (for example referenced TimePeriod immutability) from the implemented official enrollment policy rejecting cross-cohort enrollment.
- Define testing and evaluation strategy, including shared-room policy treatment, actual-interval availability/occupancy, and period historical consistency.

### Deliverable

An approved, internally consistent documentation baseline with open decisions explicitly tracked.

### Completion Criteria

- Requirements, constraints, architecture, tests, and roadmap are consistent.
- No outdated one-room or non-overlapping-timeslot assumptions remain.
- Unresolved decisions are documented without invented policies.

## Phase 2: Domain Models and Tests

### Tasks

- Implement Department, Section, Student, Examination, Room, TimePeriod, and Timeslot models.
- Implement derived Cohort and enrollment mappings; capture a student's section-derived cohort and official cross-cohort policy validation support.
- Implement timetable solution models, room allocations, enums/statuses, and policy value objects/interfaces (usable capacity, room-sharing/separation policy including explicit unverified state).
- Implement Pydantic validation and domain-level invariants; ensure referenced TimePeriod immutability and explicit availability semantics are representable.
- Add unit tests for models, cohort derivation, section membership, enrollment policy classification, period immutability, policy values, and capacity calculations.

### Deliverable

Tested concrete domain model package.

### Completion Criteria

- Valid entities and relationships parse and validate correctly.
- Invalid references, duplicates, and invalid values are rejected.
- Cohort derivation and enrollment ownership follow the specification.
- Unit tests pass.

## Phase 3: Data Loading and Validation

### Tasks

- Implement JSON dataset loading and synthetic sample generation.
- Implement full input validation for references, list uniqueness, periods, timeslots, rooms, exams, students, and sections.
- Allow overlapping timeslots and non-contiguous dates.
- Distinguish structural validation errors from semantic issues: official cross-cohort enrollment-policy violations, referenced TimePeriod change rejection, zero-capacity/no-eligible-timeslot scheduling issues, and missing/unverifiable sharing policy; accept and explicitly report zero-enrollment examinations.
- Implement explicit room availability semantics (`null`/empty/list permission plus overlapping timeslot non-transfer) and actual-interval coverage rules.
- Add sample datasets and validation tests.
- Implement consistent configuration loading and validation, including policy status reporting.

### Deliverable

A working dataset loading and validation module with sample data.

### Completion Criteria

- Valid datasets load into structured models.
- Invalid datasets produce meaningful errors.
- Overlapping timeslot definitions and skipped dates are accepted.
- Unit tests pass.

## Phase 4: Preprocessing and Indexes

### Tasks

- Derive cohorts, sections, and enrollment mappings; enforce the official cohort-match policy in semantic preparation and retain zero-enrollment examinations with explicit reporting.
- Convert timeslots to actual date-time intervals and preserve resolved interval metadata for validation/export.
- Compute usable room capacities and availability indexes under explicit `available_intervals` window coverage semantics.
- Build candidate timeslot indexes and temporal compatibility data.
- Prepare lookup structures for scheduling and validation, including actual-interval room occupancy needs.
- Add preprocessing tests.

### Deliverable

Reusable problem-preparation structures independent of algorithms.

### Completion Criteria

- Derived data matches authoritative input.
- Usable capacity and datetime conversions match manually verified examples.
- Preprocessing is deterministic and tested.

## Phase 5: Weighted Conflict Graph

### Tasks

- Construct conflict graph vertices for logical examinations.
- Construct edges and weights from shared students.
- Implement adjacency, degree, and graph statistics.
- Integrate cohort and temporal metadata needed by scheduling.
- Add unit tests and graph statistics output.

### Deliverable

A correct weighted conflict graph module.

### Completion Criteria

- Vertices, edges, weights, adjacency, and degrees match hand-verified examples.
- Graph construction uses student enrollment as the source of truth.
- Tests pass.

## Phase 6: Hard-Constraint and Temporal Feasibility Engine

### Tasks

- Implement hard constraints H1–H14 in a centralized constraint engine.
- Implement actual-datetime overlap and two-hour-break checking.
- Implement examination eligibility and duration checks.
- Implement usable-capacity aggregation across shared rooms and overlapping intervals using actual datetimes.
- Implement H8 room availability with explicit `available_intervals` interval coverage, ensuring availability does not transfer from overlapping timeslots.
- Implement room-sharing policy interface and explicit reporting for missing/unverifiable policy configuration; never invent separation rules or blanket exclusivity.
- Implement deterministic structured violation reporting.
- Add tests for each hard constraint and boundary condition.

### Deliverable

A reusable feasibility engine used by algorithms and mirrored independently later by the validator.

### Completion Criteria

- Every H1–H14 rule is enforced and tested.
- Temporal checks use actual intervals and correctly handle overlapping timeslots.
- Room capacity checks aggregate total occupancy against usable capacity.
- Policy-dependent behavior is not hardcoded.

## Phase 7: Room Allocation Engine

### Tasks

- Implement student-level allocation of enrolled students to rooms.
- Support single-room and multi-room examination allocations.
- Support multiple sections sharing rooms and different examinations sharing a room subject to policies.
- Enforce every student allocated exactly once, explicit timeslot availability semantics, usable capacity over actual overlapping intervals, and sharing policy through the configurable interface.
- Report policy missing/unverifiable outcomes explicitly; do not claim shared-room allocation valid without policy verification.
- Implement deterministic allocation ordering and rollback/tentative allocation support.
- Add unit tests for multi-room, shared-room, capacity, and rollback cases.

### Deliverable

A dedicated room allocation component with structured results and failure reasons.

### Completion Criteria

- Every enrolled student is allocated exactly once per examination.
- Multi-room and shared-room allocations pass constraint checks.
- Allocation state can be restored cleanly.
- Tests pass.

## Phase 8: First-Fit

### Tasks

- Implement deterministic First-Fit using problem preparation, constraint engine, and room allocation engine.
- Process examinations in stable order and timeslots chronologically.
- Enforce all hard constraints and report heuristic failure without claiming infeasibility.
- Add unit and integration tests for greedy success and failure.

### Deliverable

A working First-Fit baseline implementation.

### Completion Criteria

- First feasible assignment is selected deterministically.
- Multi-room allocation works within First-Fit.
- Failure status is reported distinctly from `INFEASIBLE`.
- Tests pass.

## Phase 9: DSatur with Bounded Backtracking

### Tasks

- Implement saturation-degree calculation and tie-breaking rules.
- Implement temporal-aware and room-aware candidate generation.
- Integrate room allocation into the search.
- Implement configurable bounded backtracking and complete state rollback.
- Track search nodes, statuses, and effort statistics.
- Add tests for candidate ordering, backtracking, state restoration, and status distinction.

### Deliverable

A working room-aware, temporal-aware DSatur constructor.

### Completion Criteria

- Selection and tie-breaking follow the specification.
- Backtracking restores assignments, allocations, and occupancy correctly.
- Search-limit and infeasibility outcomes are distinct.
- Tests pass.

## Phase 10: Simulated Annealing

### Tasks

- Implement soft objectives S1–S5 and configurable combined objective C(S).
- Implement isolated candidate generation for timeslot changes, room reallocations, room combination changes, and feasible swaps.
- Integrate constraint checks and room allocation for affected examinations.
- Implement acceptance probability, geometric cooling, termination, and best-solution preservation.
- Implement configurable parameters, reproducible RNG, and optimization history.
- Add tests for objective calculations, feasibility preservation, acceptance, rollback, and reproducibility.

### Deliverable

A working Simulated Annealing optimizer with tested objective function.

### Completion Criteria

- Objective components and combined cost match manually verified examples.
- Feasible initial solutions remain feasible.
- Infeasible candidates are rejected without mutating current/best states.
- Best feasible solution is preserved and results are reproducible with a seed.
- Tests pass.

## Phase 11: Independent Validation and Evaluation

### Tasks

- Implement the independent validator against H1–H14 without relying on algorithm state, with direct emission/tests for every hard code including H2 cohort-index synchronization.
- Ensure the validator reconstructs actual intervals/occupancy and independently reevaluates H7 sharing policy, reporting missing/unverifiable policy explicitly.
- Implement validation report structures with affected identifiers.
- Implement evaluation metrics for all defined metrics and objective components, including zero-enrollment and expected-unscheduled reporting.
- Implement algorithm comparison and repeated-seed experiment summaries.
- Implement deterministic small/medium/large benchmark datasets, a configurable benchmark harness with runtime/search-effort/peak-memory measurement, and measured comparison records (`docs/evaluation/benchmarks.md`, `results/benchmarks/`).
- Implement JSON/CSV export data preparation (`data/exporter.py`) including resolved timeslot/period intervals, configuration/policy metadata, benchmark records, and experiment records.
- Add unit and integration tests for validator, metrics, benchmarks, comparison, and export.

### Deliverable

A working validation, evaluation, and reporting module.

### Completion Criteria

- Independent validator detects deliberately corrupted schedules across all hard constraints, with direct H1–H14 unit coverage including H2.
- Metrics and repeated-run statistics are reproducible and correct, including explicit zero-enrollment/unscheduled reporting and soft/hard separation.
- Algorithm comparison and benchmark reports disclose statuses, feasibility, quality, runtime, effort, memory proxy, and configuration.
- Tests pass.

## Phase 12: Streamlit Integration and Visualization

### Tasks

- Implement dataset upload, synthetic demo generation, validation display, and statistics.
- Implement configuration controls for policies, objective weights, search limits, and SA parameters.
- Integrate scheduling, validation, optimization, and evaluation through application services.
- Display timetable, multi-room allocations, validation reports, and objective/optimization histories.
- Surface official enrollment policy, zero-enrollment notices, referenced-period status, room availability limitations, and policy-unverified results clearly.
- Implement evaluation charts including zero-enrollment reporting, algorithm comparison tables, and JSON/CSV downloads.
- Implement cohort/section membership visibility, referenced-period status, per-room occupancy timelines, and cohort/section-grouped timetable views; report any remaining deferred polish honestly.
- Add integration tests and UI-independent service tests.

### Deliverable

A complete interactive application using the core engine.

### Completion Criteria

- Users can execute the supported workflow without the command line.
- UI contains no algorithm or constraint logic.
- Statuses, official policy assumptions, zero-enrollment notices, current/best SA costs, and validation results are clearly displayed.
- Exports work and integration tests pass; implemented UI enhancements are covered by presentation tests, and deferred polish is tracked rather than falsely claimed as implemented.

## 11.2 Development Rules

- Do not implement all phases at once.
- Do not introduce unnecessary abstractions before their need is established.
- Test each algorithmic component independently from the UI.
- Keep the UI separate from the scheduling engine.
- Keep constraint definitions in one authoritative engine mirrored independently by the validator.
- Do not hardcode policies or assume fixed section sizes.
- Record design decisions that affect correctness.
- Update documentation only with approved requirement changes.
- Report unresolved policies honestly rather than inventing rules.
