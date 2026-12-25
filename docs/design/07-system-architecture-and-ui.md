# 7. System Architecture and User Interface

## 7.1 Architecture Principle

The system shall use a modular layered architecture.

The scheduling engine must remain independent of Streamlit. The UI is responsible for presentation and user interaction, not domain rules, constraint logic, room allocation, or algorithm implementation.

Core modules must not import Streamlit, call `st.*`, read interactive input, or use console output for application behavior.

## 7.2 Architecture Overview

```mermaid
flowchart TD
    UI[Streamlit Presentation] --> Services[Application Services]
    Services --> Domain[Domain Models and Policy Abstractions]
    Services --> Data[Data Loading, Validation, Export, Synthetic, Benchmarks]
    Services --> Prep[Problem Preparation and Indexes]
    Services --> Sched[Scheduling Orchestration and Algorithms]
    Services --> Opt[Optimization Engine]
    Services --> Val[Independent Validator]
    Services --> Eval[Evaluation and Reporting]
    Services --> Infra[Infrastructure Configuration]

    Prep --> Domain
    Prep --> Graph[Conflict Graph and Metrics]
    Sched --> Constraints[Constraint and Feasibility Engine]
    Sched --> Alloc[Room Allocation Engine]
    Sched --> Algorithms[First-Fit, DSatur, Search]
    Opt --> Constraints
    Opt --> Alloc
    Opt --> Objective[Objective C(S)]
    Val --> Domain
    Val --> Data
    Val --> Policies[Room-Sharing and Capacity Policies]
    Eval --> Val
    Eval --> Objective
    Graph --> Domain
    Constraints --> Domain
    Alloc --> Domain
```

The core engine includes domain models and policies, data management, problem preparation, conflict-graph construction, constraint and feasibility checking, a dedicated room allocation engine, scheduling and algorithms, optimization, independent validation, and evaluation. These components must remain usable without the Streamlit interface and through a future API/front-end.

Data import/export, synthetic and deterministic benchmark dataset generation belong to `data/`. `infrastructure/` contains technical configuration only; serialization and export are not infrastructure-specific responsibilities.


## 7.3 Presentation Layer

Technology: Streamlit, with the multipage `pages/` convention, `src/scheduler/ui/navigation.py`, and a thin application entry point (`app.py`).

Responsibilities:

- Dataset upload and synthetic demo generation.
- Dataset validation, policy-status, and statistics display.
- Policy and algorithm configuration.
- Triggering scheduling, validation, optimization, and evaluation.
- Timetable and room-allocation views.
- Validation report display, including explicitly unverified policy checks.
- Evaluation charts, comparison tables, and objective/optimization-history views.
- Result export.

The presentation layer must not contain algorithm logic, constraint implementations, room allocation logic, or independent validation logic. Core modules must not import Streamlit or call `st.*`.

## 7.4 Application Services Layer

Contains `services/dataset_service.py`, `services/scheduling_service.py`, `services/evaluation_service.py`, and `services/presentation_service.py`.

Responsibilities:

- Coordinate dataset loading, preparation, scheduling, validation, optimization, evaluation, and export operations.
- Read and validate user configuration and applicable policies.
- Invoke algorithms and engines through explicit service interfaces.
- Return structured results and errors to the UI.
- Ensure that failed optimization does not destroy a valid timetable.
- Provide Streamlit-independent presentation view-models for cohort/section membership, referenced-period status, exam-section mappings, timetable groupings, and per-room occupancy timelines.

The application layer must not embed algorithm-specific implementation details or domain constraint logic.

## 7.5 Domain Models and Policy Abstractions

Contains `domain/models.py`, `domain/timetable.py`, `domain/enums.py`, and `domain/policies.py`.

Contains:

- Entities: Department, Section, Student, Examination, Room, TimePeriod, Timeslot, and derived Cohort.
- Student enrollment as the authoritative source (`Student.exam_ids`), with cohort membership derived from Section records.
- Solution entities: timetable, examination assignments, room allocations, and scheduling status values.
- Policy abstractions and value objects: usable-capacity calculation, room-sharing/separation policy interface, and objective weights/thresholds.
- Enum/status definitions such as `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`.

The domain layer must not depend on Streamlit or presentation modules. Domain policy interfaces must not invent university policy values; missing required policy information must be representable as an explicit unverified/configuration error.

## 7.6 Data, Problem Preparation, and Conflict Graph

### 7.6.1 Data Layer

Contains `data/loader.py`, `data/validator.py`, `data/exporter.py`, `data/synthetic.py`, `data/benchmarks.py`, and `data/benchmark_scenarios.py`.

Responsibilities:

- JSON input loading and structural parsing.
- Structural and semantic input validation, including reference integrity, duplicate detection, official cross-cohort enrollment policy checks, zero-enrollment reporting, and immutability checks for referenced TimePeriods.
- Synthetic sample and deterministic small/medium/large benchmark dataset generation, with committed canonical benchmark JSON files under `data/benchmarks/` and eleven targeted scenario datasets under `data/benchmarks/scenarios/`.
- JSON and CSV serialization/export for datasets, timetables, validation/evaluation results, benchmark records, configuration, and policy metadata.
- Export of resolved timeslot/examination intervals needed to interpret a saved timetable reproducibly.

JSON/CSV dataset serialization and export responsibilities remain in `data/` (`data/exporter.py`). They are not moved to infrastructure.

### 7.6.2 Problem Preparation Layer

Contains `preparation/problem_builder.py`, `preparation/enrollment_index.py`, `preparation/cohort_index.py`, `preparation/room_requirements.py`, and `preparation/time_index.py`.

Responsibilities:

- Build derived cohort and section indexes from authoritative input.
- Derive enrollment mappings and examination enrollment counts from `Student.exam_ids`.
- Compute room requirements, usable capacities, and availability indexes.
- Convert dated timeslots and examinations into actual datetime intervals.
- Build candidate timeslot/room indexes, cached actual examination intervals, and temporal compatibility information; derive exact enrollment-pattern counts for repeated feasibility/objective checks.
- Assemble a scheduling-ready problem object from domain data and policies.

Problem preparation produces reusable structures independent of any algorithm.

### 7.6.3 Conflict Graph Layer

Contains `graph/conflict_graph.py` and the graph metrics module. The agreed target name is `graph/graph_metrics.py`; the current repository contains `graph/graph_metric.py` with the same intended responsibility (see section 7.14).

Responsibilities:

- Build the weighted undirected examination conflict graph from shared-student conflicts.
- One vertex per logical examination; edge weight equals shared student count.
- Compute graph statistics such as degrees, density, and conflict metrics.
- Keep temporal compatibility data associated with preparation rather than treating graph coloring as sufficient for feasibility.

## 7.7 Constraint and Feasibility Engine

Contains `constraints/student_constraints.py`, `constraints/temporal_constraints.py`, `constraints/cohort_constraints.py`, `constraints/room_constraints.py`, and `constraints/feasibility_checker.py`.

Contains the single centralized implementation of hard constraints H1–H14 and candidate feasibility checks, including:

- Examination completeness and cohort synchronization checks.
- Actual-datetime overlap and minimum-break checks.
- Eligibility and duration checks.
- Referential and allocation consistency checks.
- Room availability checks using explicit `available_intervals` datetime window coverage over the complete examination interval.
- Usable capacity and shared-room occupancy checks evaluated over actual overlapping intervals.
- Shared-room separation/integrity checks delegated to the configured policy interface, with explicit policy-unavailable outcomes.

The engine provides deterministic feasibility results and structured violation information while scheduling and optimization run. Algorithm code must not maintain divergent hard-constraint definitions. This component is not the independent validator; it supports search decisions rather than only post-hoc verification.

## 7.8 Dedicated Room Allocation Engine

Contains `allocation/room_allocator.py`, `allocation/allocation_state.py`, and `allocation/allocation_result.py`.

The room allocation engine is a reusable component shared by scheduling and optimization, responsible for:

- Allocating every enrolled student of an examination to exactly one room allocation.
- Supporting one or multiple rooms per examination and multiple sections sharing rooms.
- Respecting room availability, usable capacity aggregated across simultaneous examinations, and the configured room-sharing/separation policy.
- Computing occupancy from actual overlapping examination intervals; room occupancy and capacity are never evaluated from timeslot identifiers alone.
- Returning structured allocation results, failure reasons, and explicit policy-unverified results.
- Supporting deterministic behavior and tentative allocation/rollback during backtracking and optimization moves.

Room allocation must not be hardcoded into the Streamlit UI or duplicated independently inside First-Fit, DSatur, or Simulated Annealing. Different examinations may be allocated to the same physical room simultaneously only when capacity and the configured sharing/separation policy permit it; blanket room exclusivity is not assumed.

## 7.9 Scheduling Engine and Algorithms

Contains `scheduling/scheduler.py`, `scheduling/schedule_state.py`, `scheduling/candidate_generator.py`, and `algorithms/base.py`, `algorithms/first_fit.py`, `algorithms/dsatur.py`.

Responsibilities:

- First-Fit deterministic construction.
- DSatur search and saturation-degree selection.
- Candidate generation using actual temporal feasibility and room allocation.
- Bounded backtracking and complete state restoration, including room allocation/occupancy state.
- Search statistics and honest status determination.
- Shared scheduling state for examination assignments and room allocations.

Algorithms use the constraint engine, room allocation engine, problem preparation structures, and policy interfaces. They must not depend on presentation components.

## 7.10 Optimization Engine

Contains `optimization/simulated_annealing.py`, `optimization/neighborhood.py`, `optimization/objective.py`, and `optimization/acceptance.py`.

Responsibilities:

- Soft-objective implementation `C(S)` with components S1–S5.
- Neighborhood operations for timeslot changes, room reallocation, room-combination changes, and feasible examination swaps.
- Room moves invoke the reusable room allocation engine and shared-room policy; they must not implement private allocation logic.
- Acceptance probability, geometric cooling, and termination.
- Separate current and best feasible solution management.
- Optimization history recording and reproducible random-number handling.

## 7.11 Independent Validator

Contains `validation/schedule_validator.py`.

The independent validator is separate from the scheduling and optimization algorithms. Given the original input, configuration/policies, and a resulting timetable, it independently checks H1–H14 and reports structured violations with affected identifiers.

It must not trust feasibility flags or cached allocation/occupancy state supplied by First-Fit, DSatur, or Simulated Annealing. For H2, it compares scheduled examinations against the cohort index's expected examinations and emits synchronization violations directly rather than relying on algorithm checks. It reconstructs actual intervals and room occupancy, rechecks usable capacity and availability from the original input, and re-evaluates room-sharing/separation policy for different examinations sharing a room at overlapping times. If required policy information is unavailable, it must report that H7 cannot be verified rather than claiming the timetable is valid.

## 7.12 Evaluation and Reporting

Contains `evaluation/metrics.py`, `evaluation/fairness.py`, `evaluation/reporting.py`, `evaluation/benchmarks.py`, `evaluation/scenarios.py`, and `evaluation/sensitivity.py`.

Contains:

- Soft-objective component evaluation and combined cost.
- Hard-constraint violation summary from the validator.
- Metrics calculation, including zero-enrollment counts/IDs, room utilization, cohort fairness analysis, student gaps, rooms used, fragmentation, timeslots used, and search effort.
- Algorithm comparison and repeated-seed experiment summaries.
- A configurable benchmark harness that runs First-Fit/DSatur/DSatur+SA on the committed benchmark datasets (ten SA seeds by default), measures wall-clock runtime and a separate `tracemalloc` peak-memory proxy, and records statuses, quality, and search effort. Benchmark dataset definitions live in `data/benchmarks.py` and export serialization lives in `data/exporter.py`; the harness itself has no Streamlit dependency and can run from `python -m scheduler.evaluation.benchmarks`.
- A scenario harness (`scenarios.py`) using targeted edge-case datasets and metadata, plus a sensitivity harness (`sensitivity.py`) that changes one parameter group at a time and exports variant summaries and per-seed records.
- Validation/policy status reporting and export data preparation.

Round-based cohort fairness is a soft-policy measurement. The implemented formula is the exam-count-weighted variance of cohort mean normalized positions across chronologically ordered used rounds (`timeslot` by default, optionally `day`); university acceptance of the formula and default weights remains a policy question documented in document 12.

## 7.13 Infrastructure Configuration

Contains `infrastructure/configuration.py`.

Responsibilities:

- Technical configuration loading and validation.
- Runtime parameter defaults and infrastructure-specific concerns such as file locations and software environment metadata.
- Supplying configuration values and policy parameters to application services.

Infrastructure must remain focused on technical configuration and infrastructure concerns. JSON/CSV dataset serialization and export belong to `data/exporter.py`, not to `infrastructure/`.

## 7.14 Project Structure

The agreed package organization is:

```text
src/scheduler/
├── domain/
│   ├── models.py
│   ├── timetable.py
│   ├── enums.py
│   └── policies.py
│
├── data/
│   ├── loader.py
│   ├── validator.py
│   ├── exporter.py
│   ├── synthetic.py
│   ├── benchmarks.py
│   └── benchmark_scenarios.py
│
├── preparation/
│   ├── problem_builder.py
│   ├── enrollment_index.py
│   ├── cohort_index.py
│   ├── room_requirements.py
│   └── time_index.py
│
├── graph/
│   ├── conflict_graph.py
│   └── graph_metrics.py
│
├── constraints/
│   ├── student_constraints.py
│   ├── temporal_constraints.py
│   ├── cohort_constraints.py
│   ├── room_constraints.py
│   └── feasibility_checker.py
│
├── allocation/
│   ├── room_allocator.py
│   ├── allocation_state.py
│   └── allocation_result.py
│
├── algorithms/
│   ├── base.py
│   ├── first_fit.py
│   └── dsatur.py
│
├── scheduling/
│   ├── scheduler.py
│   ├── schedule_state.py
│   └── candidate_generator.py
│
├── optimization/
│   ├── simulated_annealing.py
│   ├── neighborhood.py
│   ├── objective.py
│   └── acceptance.py
│
├── validation/
│   └── schedule_validator.py
│
├── evaluation/
│   ├── metrics.py
│   ├── fairness.py
│   ├── reporting.py
│   ├── benchmarks.py
│   ├── scenarios.py
│   └── sensitivity.py
│
├── services/
│   ├── dataset_service.py
│   ├── scheduling_service.py
│   ├── evaluation_service.py
│   └── presentation_service.py
│
├── infrastructure/
│   └── configuration.py
│
└── ui/
    ├── calendar_payload.py
    ├── charts.py
    ├── formatting.py
    ├── navigation.py
    ├── state.py
    └── components/
        ├── metric_card.py
        ├── page_header.py
        ├── status_badge.py
        └── timetable_calendar.py
```

This is the agreed architectural organization, not an instruction to force every module to exist before it is needed or to keep empty placeholder modules implemented prematurely. Package initialization files and `ui/components/` contents may be present as repository scaffolding.

Implemented repository state:

- Core packages under `src/scheduler/` implement domain models, data loading/validation/export/synthetic and benchmark/scenario dataset generation, preparation, conflict graph, constraints, room allocation, First-Fit, DSatur, Simulated Annealing, independent validation, evaluation (including benchmark, scenario, and sensitivity harnesses), application and presentation services, and configuration.
- The Streamlit application is implemented in `app.py`, `pages/`, and `src/scheduler/ui/` and uses the service layer rather than embedding scheduling logic.
- The graph metrics module is named `src/scheduler/graph/graph_metric.py` (singular), a non-functional naming difference from the target name `graph_metrics.py`.
- `data/exporter.py` owns JSON/CSV serialization; `infrastructure/configuration.py` owns technical configuration.
- `src/scheduler/ui/components/` contains shared page headers, metric grids, status badges, and the CCv2 timetable calendar; `calendar_payload.py` and `charts.py` hold pure display-payload/chart helpers.

The Streamlit interface uses the multipage `pages/` convention. Each page implements one screen, while `app.py` remains the thin entry point and uses `ui/navigation.py`. Presentation modules must not contain algorithm logic.

Uploaded datasets are parsed and validated in memory for the active Streamlit session; the application does not persist uploads or server-side scheduling state to disk. Users can download the loaded dataset and generated results.

## 7.15 UI Requirements and Implemented Coverage

The redesigned interface uses a warm editorial academic-ledger direction: paper/ink surfaces with matching dark mode, Fraunces headings, Instrument Sans body text, JetBrains Mono for dates/times/IDs, restrained icons, muted department colors, and rules/borders instead of card-heavy shadows. `.streamlit/config.toml` owns native app theming; shared components own page headers, metric grids, and status badges, and component-scoped CSS is limited to the timetable calendar. Native Streamlit controls and `st.echarts_chart` are used for interaction and charts.

The Streamlit UI implements the following screens.

### Overview

Displays dataset and latest-run metrics, completion progress, recent activity, system readiness for dataset/configuration/engine/results, navigation links to the other pages, and a one-click default demo quick start (generate demo dataset, save default configuration, run scheduler, open Timetable) when the workspace is empty.

### Dataset Section

Implemented:

- Upload and structural validation of JSON datasets; CSV uploads are intentionally rejected.
- Reproducible synthetic demo dataset generation with configurable department, section, student, examination, room, day, and seed counts.
- Capacity pre-check comparing aggregate usable seat-slots with total student-exam sittings, plus largest examination enrollment with largest usable room, flagging aggregate shortfalls and room-splitting needs.
- Structural errors and semantic issue reporting.
- Statistics for departments, sections, students, examinations, rooms, time periods, timeslots, enrollments, and zero-enrollment examinations.
- Explicit zero-enrollment examination notice listing affected examination IDs.
- Derived membership views selectable between cohort and section membership.
- Entity tables for students, examinations, rooms (including usable capacity and availability windows), timeslots, sections, and departments, selectable through a resource switcher.
- Download of the currently loaded dataset JSON.

Dataset contents are held only in Streamlit session state and are not written to `data/uploads/` or any other filesystem location. Implemented derived views show cohort and section membership derived from authoritative section/student records, and referenced TimePeriod status with immutability and resolved intervals. A sample-dataset gallery is deferred.

### Configuration Section

Implemented:

- Usable-capacity factor (default `0.5`) and minimum student break (default `120` minutes).
- Room-sharing policy mode: unconfigured/unverified, deny all different-examination sharing, allow all sharing, or explicitly allowed exam pairs.
- Official enrollment-policy information stating that cross-cohort enrollment is rejected; no exception checkbox or exception status is offered, and legacy exception payloads reconcile to the official policy.
- Algorithm selection among First-Fit, DSatur, and DSatur with Simulated Annealing.
- DSatur search-node limit.
- Simulated Annealing parameters and random seed.
- Soft-objective weights and thresholds for S1–S5.
- Saving the configuration validates semantic constraints, builds the scheduling problem, and clears previous session results.
- Saved-configuration summary with algorithm, Simulated Annealing state, room-sharing policy, capacity factor, and minimum break.

### Timetable (`pages/3_Results.py`, visible label Timetable)

Implemented:

- Timetable visualization tabs in a read-only CCv2 component: calendar grid (day columns across configured periods with actual resolved times, examination cards, department colors, academic year, student counts, and room names), actual-time timeline, day × period load map, agenda, and room occupancy board.
- Filters for day, department, academic year, section, room, and unscheduled visibility, plus a clear-filters action; options derive from the full dataset and latest schedule.
- Peak concurrent demand summary above the calendar: busiest day and period, student count, usable capacity, and utilization percentage.
- Floating absolute-positioned inspector overlay with hover/focus preview, click or keyboard pinning, `Esc` dismissal, reduced-motion support, an agenda fallback for narrow screens, an unscheduled tray, and explicit unresolved-placement reporting.
- Configured run control using the saved algorithm and SA settings; scheduling status, policy status, objective/hard-violation/runtime metrics, and zero-enrollment notices.
- Read-only schedule table with resolved times, rooms, student counts, and cohort/section context.
- Independent validation report with violations and affected identifiers.
- Timetable JSON/CSV, allocations CSV, and evaluation JSON downloads.

### Run metrics (`pages/5_Run_Metrics.py`)

Implemented:

- Latest-run status and policy badges with objective total, hard violations, scheduled count, runtime, search nodes, SA iterations, and allocation calls.
- Peak-demand summary and student-load summary (average exams per active student-day, maximum exams for one student in a day, and same-day consecutive pairs).
- Objective component metrics and a Simulated Annealing convergence chart/table when optimization history exists.
- Room occupancy timeline with room filter and usable-capacity warnings.
- Independent constraint validation status and violation table, reported separately from solver status.

### Evaluation Section

Implemented:

- Problem-preparation and conflict-graph statistics plus a conflict-edge table.
- Algorithm comparison summary table, full-metrics table, and ECharts horizontal bar charts for objective, runtime, scheduled/unscheduled counts, and room utilization.
- Repeated Simulated Annealing experiment summary, per-seed table, and ECharts per-seed final-objective chart.
- Evaluation JSON/CSV downloads, including fairness, objective components, room utilization, zero-enrollment count, rooms/timeslots used, student-gap values, and validation status in comparison rows.

A graphical layout of the conflict graph remains a deferred UI enhancement.

### Export

Users can export timetable, allocation, and evaluation data in JSON and CSV formats. Exported results include configuration and policy metadata, resolved timeslot/period intervals, objective settings, zero-enrollment/unscheduled reporting, and algorithm parameters needed for interpretation. Benchmark raw records are exported by the evaluation harness to `results/benchmarks/`.

### Implemented Derived Views and Deferred Polish

- **Cohort/section membership visibility (implemented):** the Dataset page shows derived `(department_id, academic_year)` cohorts and the sections/students belonging to each without treating cohorts as independently editable entities.
- **Referenced-period status (implemented):** the Dataset page shows which TimePeriods are referenced by Timeslots, their immutability, and resolved intervals for historical interpretation.
- **Room occupancy timelines (implemented):** the Run metrics page and timetable room board provide per-room, actual-time occupancy entries and usability context; peaks above usable capacity are flagged.
- **Timetable visualizations (implemented):** the Timetable page uses a read-only CCv2 visualization tab set (calendar day × period grid, actual-time timeline, day × period load map, agenda, and room board) with deterministic colors, filtering, a floating absolute-positioned inspector, an agenda fallback, an unscheduled tray, and component-scoped theme tokens.
- **Derivation layer:** `services/presentation_service.py` builds calendar/occupancy/membership view models without importing Streamlit; `ui/calendar_payload.py`, `ui/charts.py`, and `ui/formatting.py` prepare display payloads; `ui/components/` owns shared visual elements.
- **Deferred polish:** a sample-dataset gallery and graphical conflict-graph layout remain deferred until core requirements and validation are complete.

## 7.16 Future Interface Migration

A future version may replace Streamlit with a React/TypeScript frontend and FastAPI backend.

The scheduling engine, problem preparation, constraint engine, room allocation engine, algorithms, optimization engine, independent validator, and evaluation logic must remain reusable. Migration may require changes to serialization, API contracts, and application integration, but should not require rewriting the core algorithms.
