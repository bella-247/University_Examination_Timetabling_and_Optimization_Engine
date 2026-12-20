# Project Documentation

## University Examination Timetabling and Optimization System

This directory contains the authoritative design documentation for the project.

The project develops a resource-constrained university examination timetabling system using graph-coloring heuristics and metaheuristic optimization over a cohort-based academic structure, actual calendar time intervals, multi-room allocations, and shared room capacity.

## Documentation Index

| File | Responsibility |
|---|---|
| `01-introduction-and-scope.md` | Project purpose, objectives, scope, terminology |
| `02-overall-system-description.md` | Product perspective, users, environment, workflow, outcomes, assumptions |
| `03-functional-requirements.md` | Functional requirements and system capabilities |
| `04-data-model-and-input-specification.md` | Academic hierarchy, entities, JSON input, validation, derived data |
| `05-scheduling-constraints-and-objective.md` | Hard constraints H1–H14, soft objectives S1–S5, objective C(S) |
| `06-algorithm-specifications.md` | First-Fit, DSatur with bounded backtracking, Simulated Annealing |
| `07-system-architecture-and-ui.md` | Architecture, modules, target structure, UI requirements |
| `08-non-functional-requirements.md` | Quality attributes, configurability, reliability, engineering constraints |
| `09-testing-and-acceptance-criteria.md` | Testing strategy, edge cases, acceptance criteria |
| `10-evaluation-and-experimental-methodology.md` | Metrics, algorithm comparison, experiments, reporting |
| `11-implementation-roadmap.md` | Twelve implementation phases and deliverables |
| `12-risks-limitations-and-future-work.md` | Risks, limitations, resolved implementation choices, remaining policy/evaluation questions, future enhancements |

Related project documents:

- [`../requirements/SRS.md`](../requirements/SRS.md) — Software Requirements Specification aligned with this design baseline.
- [`../../README.md`](../../README.md) — Project overview and documentation entry point.
- [`../architecture/architecture.md`](../architecture/architecture.md), [`../algorithms/algorithms.md`](../algorithms/algorithms.md), [`../evaluation/experiments.md`](../evaluation/experiments.md), and [`../evaluation/benchmarks.md`](../evaluation/benchmarks.md) — concise navigation summaries and measured benchmark results pointing to the detailed design documents.

## Baseline Requirements Summary

- Academic hierarchy: Department → Academic Year → Sections → Students.
- Cohort: derived pair `(department, academic_year)`.
- Cohort synchronization: all sections of a cohort take their common logical examination simultaneously; one scheduling assignment per logical examination.
- Sections may share rooms and an examination may require multiple rooms; every enrolled student is allocated to exactly one room per examination through a dedicated reusable allocation engine.
- Rooms may host multiple sections and different examinations simultaneously subject to usable capacity and a configurable room-sharing/separation policy. Blanket room exclusivity does not apply; missing/unverifiable policy is reported explicitly.
- Usable room capacity: `floor(physical_capacity * factor)` with configurable factor defaulting to `0.5`, applied to total room occupancy aggregated over actual overlapping intervals.
- Enrollment is derived from `Student.exam_ids`; the official cross-cohort enrollment policy rejects enrollments outside the student's section-derived cohort, reports semantic enrollment-policy violations separately from structural errors, and provides no exception toggle.
- Zero-enrollment examinations remain schedulable with empty room allocations and are explicitly reported in summaries, evaluation metrics, UI, and exports.
- Time model: TimePeriod and Timeslot are separate; timeslots map to actual datetimes; dates may skip days; overlapping timeslot definitions are allowed and evaluated using actual intervals. Referenced TimePeriods are immutable in the recommended initial design, with resolved intervals exported.
- Room availability uses explicit `available_intervals` actual datetime windows (`null` unrestricted, empty unavailable, otherwise the complete examination interval must be covered by the union of windows); overlapping timeslots do not transfer availability, and availability covers the complete examination interval.
- Minimum two-hour break between each student's chronologically consecutive examinations is a hard constraint evaluated using actual datetimes.
- Hard constraints: H1–H14, checked by a central constraint engine during search and independently rechecked by the validator from original input/policies without trusting algorithm flags or cached allocation state.
- Soft objectives: S1–S5 combined as `C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc`.
- Core algorithms: First-Fit, DSatur with bounded backtracking, Simulated Annealing, all using the shared room-allocation engine.
- Scheduling outcomes: `SCHEDULED`, `INFEASIBLE`, `SEARCH_LIMIT_REACHED`; heuristic failure or search-limit exhaustion is not proof of infeasibility, and missing/unverifiable policy is a distinct configuration limitation.
- Module organization follows the agreed package structure in document 07; JSON/CSV export belongs to `data/exporter.py`, and `infrastructure/` handles technical configuration only.
- Implementation roadmap: twelve phases from requirements/domain specification through Streamlit integration.

## Technology Decisions

- **Language:** Python
- **User interface:** Streamlit
- **Data models and validation:** Pydantic
- **Testing:** pytest
- **Visualization:** Apache ECharts via `st.echarts_chart`
- **Dependency management:** uv
- **Input:** JSON
- **Output:** JSON and CSV
- **Version control:** Git

The initial implementation does not require a database or a separate backend API. The core engine must remain reusable for a future React/TypeScript + FastAPI interface.

## Core Algorithms

The system implements these algorithms directly:

1. First-Fit as the deterministic baseline.
2. Room-aware, temporal-aware DSatur with bounded backtracking for initial timetable generation.
3. Simulated Annealing for improving a feasible timetable.

External optimization libraries must not replace these core implementations.

## Open Policies and Decisions

Section 12.11 of `12-risks-limitations-and-future-work.md` distinguishes:

- **Recommended initial decisions:** referenced TimePeriod immutability and resolved-interval export; explicit availability semantics; usable-capacity aggregation over actual intervals; shared allocation engine; configurable sharing-policy abstraction with explicit unverified reporting; central constraints plus independent validation; status honesty; module/export boundaries.
- **Official enrollment policy (implemented):** cross-cohort enrollment is rejected and reported as a semantic enrollment-policy violation; legacy exception settings reconcile to the official policy and no exception UI is provided.
- **Explicit zero-enrollment behavior (implemented):** examinations with no enrolled students remain schedulable without room allocations and are explicitly reported.
- **Unresolved university policy:** exact physical separation and integrity rules for different examinations sharing a room. No numeric/layout rule may be invented; missing/unverifiable policy must be reported explicitly.
- **Remaining open policy/evaluation questions:** university acceptance of the implemented fairness formula/round unit and default objective weights (documented as experimental assumptions), approved concrete room-sharing/separation policy rules, and validation on university/external datasets beyond the implemented synthetic repeated-seed, scenario, and one-group sensitivity experiments. Implemented architectural choices and profiling-guided performance work are recorded in `12-risks-limitations-and-future-work.md` section 12.11.3 and the README.

## Documentation Authority

These documents collectively define the requirements and design baseline.

If an approved design change becomes necessary, update the relevant document rather than silently changing behavior. Requirements that are explicitly configurable must remain configurable in the implementation. Documentation updates must remain consistent across this directory, `docs/requirements/SRS.md`, `README.md`, and `AGENT.md`.

## Current Scope

The design baseline supports multiple rooms per examination, student-level room allocations, shared rooms across sections and examinations under configurable policy, cohort-synchronized logical examinations, official cross-cohort enrollment policy validation, explicit zero-enrollment handling/reporting, configurable usable capacity, explicit availability semantics, referenced TimePeriod immutability, and interval-based temporal constraints including overlapping timeslots.

The implementation under `src/scheduler/` now covers the scheduling engine, validation, evaluation (including deterministic benchmark datasets, targeted scenarios, multi-seed statistics, and sensitivity analysis), services, configuration, and the Streamlit application in `app.py` and `pages/`. The UI includes derived cohort/section membership, referenced-period status, per-room occupancy timelines, and cohort/section-grouped timetable views through Streamlit-independent presentation view-models. Automated unit/integration tests cover the core engine, service/export workflows, direct H1–H14 validator cases, benchmark/scenario/sensitivity behavior, and presentation views. The unresolved university policy assumptions and model-specific experimental defaults remain explicitly documented rather than silently resolved; deferred UI polish is tracked in document 07.
