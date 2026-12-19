# University Examination Timetabling and Optimization System

An academic software engineering and algorithm design project for automatically generating and optimizing university examination timetables.

The system models a cohort-based academic structure, schedules logical examinations over actual calendar intervals, supports multi-room and shared-room allocations, enforces hard constraints, and optimizes timetable quality using graph-coloring heuristics and Simulated Annealing.

## Key Requirements

- **Academic structure:** Department → Academic Year → Sections → Students; Cohort = `(department, academic_year)`; enrollment is derived from `Student.exam_ids`.
- **Cohort synchronization:** all sections of a cohort take their common logical examination simultaneously with one scheduling assignment.
- **Proposed cross-cohort enrollment policy:** reject enrollment outside a student's section-derived cohort by default unless an explicitly approved exception exists; pending university approval and reported as a semantic policy violation.
- **Room allocation:** an examination may use multiple rooms; every enrolled student is allocated to exactly one room per examination through a dedicated reusable allocation engine; rooms may host multiple sections and different examinations simultaneously subject to capacity and policy.
- **Usable capacity:** `floor(physical_capacity * factor)` with configurable factor defaulting to `0.5`, applied to total room occupancy aggregated over actual overlapping intervals.
- **Time model:** TimePeriod and Timeslot are separate; timeslots map to actual datetimes; dates may be skipped; overlapping timeslot definitions are allowed and checked using actual intervals. Referenced TimePeriods are immutable in the recommended initial design, with resolved intervals exported.
- **Room availability:** explicit timeslot permissions (`null` all, empty none, list must include assigned timeslot); overlapping timeslots do not transfer permission, and availability covers the complete examination interval.
- **Temporal hard constraints:** no overlapping student examinations and a minimum two-hour break between chronologically consecutive examinations.
- **Constraints:** hard constraints H1–H14 checked by a central engine and independently rechecked by the validator from original input/policies without trusting algorithm flags; soft objectives S1–S5.
- **Objective:** `C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc` with configurable weights and thresholds.
- **Algorithms:** First-Fit baseline, room-aware/temporal-aware DSatur with bounded backtracking, and Simulated Annealing, all using the shared allocation engine.
- **Outcomes:** distinguish `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`; heuristic failure is not proof of infeasibility, and missing/unverifiable sharing policy is a distinct configuration limitation.

## Documentation

Start with the design documentation index:

- [`docs/design/README.md`](docs/design/README.md) — authoritative design documentation index and scope summary.
- [`docs/design/01-introduction-and-scope.md`](docs/design/01-introduction-and-scope.md) — purpose, scope, terminology.
- [`docs/design/02-overall-system-description.md`](docs/design/02-overall-system-description.md) — workflow, outcomes, assumptions.
- [`docs/design/03-functional-requirements.md`](docs/design/03-functional-requirements.md) — functional requirements.
- [`docs/design/04-data-model-and-input-specification.md`](docs/design/04-data-model-and-input-specification.md) — entities, input JSON, validation.
- [`docs/design/05-scheduling-constraints-and-objective.md`](docs/design/05-scheduling-constraints-and-objective.md) — H1–H14, S1–S5, C(S).
- [`docs/design/06-algorithm-specifications.md`](docs/design/06-algorithm-specifications.md) — First-Fit, DSatur, Simulated Annealing.
- [`docs/design/07-system-architecture-and-ui.md`](docs/design/07-system-architecture-and-ui.md) — architecture, components, UI requirements.
- [`docs/design/08-non-functional-requirements.md`](docs/design/08-non-functional-requirements.md) — quality attributes and configurability.
- [`docs/design/09-testing-and-acceptance-criteria.md`](docs/design/09-testing-and-acceptance-criteria.md) — tests, edge cases, acceptance criteria.
- [`docs/design/10-evaluation-and-experimental-methodology.md`](docs/design/10-evaluation-and-experimental-methodology.md) — metrics and experiments.
- [`docs/design/11-implementation-roadmap.md`](docs/design/11-implementation-roadmap.md) — twelve implementation phases.
- [`docs/design/12-risks-limitations-and-future-work.md`](docs/design/12-risks-limitations-and-future-work.md) — risks, open questions, future work.
- [`docs/requirements/SRS.md`](docs/requirements/SRS.md) — aligned Software Requirements Specification.
- [`docs/architecture/architecture.md`](docs/architecture/architecture.md) — architecture navigation summary.
- [`docs/algorithms/algorithms.md`](docs/algorithms/algorithms.md) — algorithms navigation summary.
- [`docs/evaluation/experiments.md`](docs/evaluation/experiments.md) — evaluation/experiments navigation summary.

## Policy and Decision Status

- **Recommended initial decisions:** referenced TimePeriod immutability and resolved-interval export; explicit availability semantics; usable-capacity aggregation over actual intervals; dedicated shared allocation engine; configurable sharing-policy abstraction with explicit unverified reporting; central constraints plus independent validation; package organization with JSON/CSV export in `data/exporter.py`.
- **Proposed policy requiring university approval:** default rejection of cross-cohort enrollment unless an explicitly approved exception exists.
- **Unresolved university policy:** the exact physical separation and integrity policy for different examinations sharing a room. It is treated as a configurable policy and must not be replaced with an invented numeric/layout rule; missing or unverifiable policy must be reported explicitly.
- See section 12.11 of the risks document for remaining open architectural/evaluation questions.

## Technology Stack

Python · Streamlit · Pydantic · pytest · Plotly · uv · JSON/CSV · Git

The initial design does not require a database or backend API, while keeping the scheduling engine independent of Streamlit for a future React/TypeScript + FastAPI interface.

## Current Implementation Status

The repository currently contains project scaffolding and early source modules based on an earlier one-room/non-overlapping-timeslot baseline; many newly organized module files are placeholders. The documentation in `docs/design/`, `docs/requirements/SRS.md`, and the architecture/algorithms/evaluation summaries is the authoritative updated baseline; implementation alignment is planned incrementally in the phases of [`docs/design/11-implementation-roadmap.md`](docs/design/11-implementation-roadmap.md).
