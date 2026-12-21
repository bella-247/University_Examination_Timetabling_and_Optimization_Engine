# University Examination Timetabling and Optimization System

An academic software engineering and algorithm design project for automatically generating and optimizing university examination timetables.

The system models a cohort-based academic structure, schedules logical examinations over actual calendar intervals, supports multi-room and shared-room allocations, enforces hard constraints, and optimizes timetable quality using graph-coloring heuristics and Simulated Annealing.

## Key Requirements

- **Academic structure:** Department → Academic Year → Sections → Students; Cohort = `(department, academic_year)`; enrollment is derived from `Student.exam_ids`.
- **Cohort synchronization:** all sections of a cohort take their common logical examination simultaneously with one scheduling assignment.
- **Official cross-cohort enrollment policy:** reject enrollment outside a student's section-derived cohort; report violations as semantic enrollment-policy errors distinct from structural reference errors. No exception UI or exception toggle is provided.
- **Room allocation:** an examination may use multiple rooms; every enrolled student is allocated to exactly one room per examination through a dedicated reusable allocation engine; rooms may host multiple sections and different examinations simultaneously subject to capacity and policy.
- **Usable capacity:** `floor(physical_capacity * factor)` with configurable factor defaulting to `0.5`, applied to total room occupancy aggregated over actual overlapping intervals.
- **Time model:** TimePeriod and Timeslot are separate; timeslots map to actual datetimes; dates may be skipped; overlapping timeslot definitions are allowed and checked using actual intervals. Referenced TimePeriods are immutable in the recommended initial design, with resolved intervals exported.
- **Room availability:** explicit `available_intervals` datetime windows (`null` unrestricted, empty unavailable, otherwise the complete examination interval must be covered by the union of windows); overlapping timeslots do not transfer availability and availability covers the complete examination interval.
- **Temporal hard constraints:** no overlapping student examinations and a minimum two-hour break between chronologically consecutive examinations.
- **Constraints and zero enrollment:** hard constraints H1–H14 checked by a central engine and independently rechecked by the validator from original input/policies without trusting algorithm flags; soft objectives S1–S5. Examinations with zero enrolled students remain schedulable with empty allocations and are explicitly reported in summaries, results, evaluation metrics, and exports.
- **Objective:** `C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc` with configurable weights and thresholds.
- **Algorithms:** First-Fit baseline, room-aware/temporal-aware DSatur with bounded backtracking, and Simulated Annealing, all using the shared allocation engine.
- **Outcomes:** distinguish `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`; unscheduled expected examinations are exposed via `AlgorithmResult.unscheduled_exam_ids`; heuristic failure is not proof of infeasibility, and missing/unverifiable sharing policy is a distinct configuration limitation.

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
- [`docs/evaluation/benchmarks.md`](docs/evaluation/benchmarks.md) — deterministic benchmarks, targeted scenarios, repeated-seed results, and performance work.
- [`docs/evaluation/sensitivity.md`](docs/evaluation/sensitivity.md) — one-parameter-group sensitivity analysis on the medium dataset.

## Policy and Decision Status

- **Recommended initial decisions:** referenced TimePeriod immutability and resolved-interval export; explicit availability semantics; usable-capacity aggregation over actual intervals; dedicated shared allocation engine; configurable sharing-policy abstraction with explicit unverified reporting; central constraints plus independent validation; package organization with JSON/CSV export in `data/exporter.py`.
- **Official enrollment policy:** cross-cohort enrollment is rejected and reported as a semantic enrollment-policy violation; legacy exception settings are ignored on reconciliation and no exception toggle is offered.
- **Implemented zero-enrollment behavior:** examinations with no enrolled students are schedulable without room allocations and are explicitly reported through dataset summaries, evaluation metrics, UI notices, and exports.
- **Unresolved university policy:** the exact physical separation and integrity policy for different examinations sharing a room. It is treated as a configurable policy and must not be replaced with an invented numeric/layout rule; missing or unverifiable policy must be reported explicitly.
- **Objective defaults are experimental:** equal weights, `timeslot` fairness round unit, daily-exam threshold `2`, and same-day gap threshold `180` minutes remain configurable assumptions subject to sensitivity evaluation and university acceptance.
- See section 12.11 of the risks document for resolved implementation choices and remaining policy/evaluation questions.

## Technology Stack

Python · Streamlit (Apache ECharts) · Pydantic · pytest · uv · JSON/CSV · Git

The initial design does not require a database or backend API, while keeping the scheduling engine independent of Streamlit for a future React/TypeScript + FastAPI interface.

## Current Implementation Status

The application is implemented end to end:

- **Core engine:** Pydantic domain models, JSON dataset loading/validation, synthetic dataset generation, deterministic benchmark and scenario datasets, problem preparation, conflict graph, H1–H14 constraint engine, student-level room allocator, First-Fit, DSatur with bounded backtracking, Simulated Annealing, independent validator with direct H1–H14 coverage, evaluation metrics/fairness, and JSON/CSV export.
- **Services and configuration:** dataset, scheduling, evaluation, and Streamlit-independent presentation view-model services plus serializable `EngineConfiguration`, room-sharing policy modes, official enrollment policy, and objective settings.
- **Streamlit UI:** warm editorial light/dark theme and six screens: Overview, Dataset, Configuration, calendar-first Timetable (file `pages/3_Results.py`), Run metrics, and Evaluation. Includes one-click demo quick start, dataset capacity pre-check, native filters, a CCv2 timetable with calendar/timeline/load-map/agenda/room-board tabs, floating hover/pin inspector, peak-demand and student-load insights, unscheduled tray, validation and exports, ECharts comparison/convergence charts, and repeated SA experiments.
- **Benchmarks:** committed `small`/`medium`/`large` and eleven targeted scenario JSON datasets under `data/benchmarks/`, default ten-seed `scheduler.evaluation.benchmarks`/`scenarios` harnesses, and one-group `scheduler.evaluation.sensitivity`; see [`docs/evaluation/benchmarks.md`](docs/evaluation/benchmarks.md) and [`docs/evaluation/sensitivity.md`](docs/evaluation/sensitivity.md).
- **Verification:** automated unit and integration tests are in `tests/`; run `.venv/bin/python -m pytest -q` (228 passing). Presentation/calendar/chart tests and fresh-import regression coverage are included; UI flows were checked with Streamlit's headless Agent API.
- **Defaults and assumptions:** usable capacity factor `0.5`; minimum student break `120` minutes; equal soft-objective weights `1.0`; fairness round unit `timeslot`; DSatur search limit `10,000` nodes; application SA default 50,000 maximum iterations, 500 per temperature, cooling `0.95`, seed `0`; benchmark harness SA default 200 maximum iterations, 10 per temperature, cooling `0.9`, seeds `0–9`; synthetic demo defaults generate a small reproducible dataset (the full-size synthetic dataset may be infeasible and slow).
- **Known limitations:** exact university room-sharing/separation rules and university acceptance of the fairness formula/default objective weights remain unresolved; unconfigured sharing is explicitly reported as unverified; large SA/search limits remain interactive-performance heavy; metadata outside the dataset schema is not supported in dataset JSON; evidence is limited to synthetic datasets/scenarios and a finite one-group sensitivity study; a sample-dataset gallery and graphical conflict-graph layout remain deferred.

See [`docs/design/12-risks-limitations-and-future-work.md`](docs/design/12-risks-limitations-and-future-work.md) for unresolved policy decisions and future work.
