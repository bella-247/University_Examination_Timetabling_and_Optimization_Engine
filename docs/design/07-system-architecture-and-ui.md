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
    Services --> Data[Data Loading, Validation, Export, Synthetic]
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

Data import/export and synthetic dataset generation belong to `data/`. `infrastructure/` contains technical configuration only; serialization and export are not infrastructure-specific responsibilities.


## 7.3 Presentation Layer

Technology: Streamlit, with the multipage `pages/` convention, `src/scheduler/ui/navigation.py`, and a thin application entry point (`app.py`).

Responsibilities:

- Dataset upload and sample selection.
- Dataset validation, policy-status, and statistics display.
- Policy and algorithm configuration.
- Triggering scheduling, validation, optimization, and evaluation.
- Timetable, cohort, section, room allocation, and occupancy views.
- Validation report display, including explicitly unverified policy checks.
- Evaluation charts and comparison tables.
- Result export.

The presentation layer must not contain algorithm logic, constraint implementations, room allocation logic, or independent validation logic. Core modules must not import Streamlit or call `st.*`.

## 7.4 Application Services Layer

Contains `services/dataset_service.py`, `services/scheduling_service.py`, and `services/evaluation_service.py`.

Responsibilities:

- Coordinate dataset loading, preparation, scheduling, validation, optimization, evaluation, and export operations.
- Read and validate user configuration and applicable policies.
- Invoke algorithms and engines through explicit service interfaces.
- Return structured results and errors to the UI.
- Ensure that failed optimization does not destroy a valid timetable.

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

Contains `data/loader.py`, `data/validator.py`, `data/exporter.py`, and `data/synthetic.py`.

Responsibilities:

- JSON input loading and structural parsing.
- Structural and semantic input validation, including reference integrity, duplicate detection, proposed cross-cohort enrollment policy checks, and immutability checks for referenced TimePeriods.
- Synthetic sample dataset generation.
- JSON and CSV serialization/export for datasets, timetables, validation/evaluation results, configuration, and policy metadata.
- Export of resolved timeslot/examination intervals needed to interpret a saved timetable reproducibly.

JSON/CSV dataset serialization and export responsibilities remain in `data/` (`data/exporter.py`). They are not moved to infrastructure.

### 7.6.2 Problem Preparation Layer

Contains `preparation/problem_builder.py`, `preparation/enrollment_index.py`, `preparation/cohort_index.py`, and `preparation/room_requirements.py`.

Responsibilities:

- Build derived cohort and section indexes from authoritative input.
- Derive enrollment mappings and examination enrollment counts from `Student.exam_ids`.
- Compute room requirements, usable capacities, and availability indexes.
- Convert dated timeslots and examinations into actual datetime intervals.
- Build candidate timeslot/room indexes and temporal compatibility information.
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
- Room availability checks using the defined timeslot-permission semantics plus actual interval coverage.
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

It must not trust feasibility flags or cached allocation/occupancy state supplied by First-Fit, DSatur, or Simulated Annealing. It reconstructs actual intervals and room occupancy, rechecks usable capacity and availability from the original input, and re-evaluates room-sharing/separation policy for different examinations sharing a room at overlapping times. If required policy information is unavailable, it must report that H7 cannot be verified rather than claiming the timetable is valid.

## 7.12 Evaluation and Reporting

Contains `evaluation/metrics.py`, `evaluation/fairness.py`, and `evaluation/reporting.py`.

Contains:

- Soft-objective component evaluation and combined cost.
- Hard-constraint violation summary from the validator.
- Metrics calculation, including room utilization, cohort fairness analysis, student gaps, rooms used, fragmentation, timeslots used, and search effort.
- Algorithm comparison and repeated-seed experiment summaries.
- Validation/policy status reporting and export data preparation.

Round-based cohort fairness analysis remains a soft-policy measurement; its exact formula is an unresolved design decision documented in document 12.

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
│   └── synthetic.py
│
├── preparation/
│   ├── problem_builder.py
│   ├── enrollment_index.py
│   ├── cohort_index.py
│   └── room_requirements.py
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
│   └── reporting.py
│
├── services/
│   ├── dataset_service.py
│   ├── scheduling_service.py
│   └── evaluation_service.py
│
├── infrastructure/
│   └── configuration.py
│
└── ui/
    ├── navigation.py
    └── components/
```

This is the agreed architectural organization, not an instruction to force every module to exist before it is needed or to keep empty placeholder modules implemented prematurely. Package initialization files and `ui/components/` contents may be present as repository scaffolding.

Current repository differences and handling:

- The repository already contains scaffold files corresponding to this organization under `src/scheduler/`. Many modules are currently placeholders or incomplete; the presence of a file does not mean its responsibilities are implemented.
- The graph metrics file is currently `src/scheduler/graph/graph_metric.py` (singular), while the agreed target name above is `graph_metrics.py`. This is a non-functional naming difference; no source rename is part of this documentation task. Implementation alignment may retain or rename it without changing responsibilities.
- `data/exporter.py` holds JSON/CSV serialization and export responsibilities. The former `infrastructure/exporters.py` responsibility is consolidated here; `infrastructure/` contains `configuration.py` only.
- Existing source files from the earlier one-room/non-overlapping-timeslot baseline must be migrated incrementally under the roadmap; their current presence does not establish that the design is implemented. No source files are renamed, moved, or created by the documentation task.

The Streamlit interface uses the multipage `pages/` convention. Each page implements one screen, while `app.py` remains the thin entry point and uses `ui/navigation.py`. Presentation modules must not contain algorithm logic.

Uploaded datasets are written to `data/uploads/`. This directory holds runtime artifacts only, is excluded from version control, and is not a system of record.

## 7.15 UI Requirements

### Overview

The overview page should summarize the system, its workflow, current dataset/configuration status, and point to the detailed pages.

### Dataset Section

Users shall be able to:

- Upload JSON datasets.
- Load sample datasets.
- View validation errors and validation summaries.
- View statistics for departments, academic years, cohorts, sections, students, examinations, rooms, time periods, and timeslots.
- Inspect input entities and derived cohort/section membership.
- Inspect room physical and usable capacity summaries.

Uploaded files are stored in `data/uploads/` (gitignored) as runtime artifacts.

### Configuration Section

Users shall be able to:

- Configure the usable-capacity factor with default `0.5` and preview derived usable capacities.
- Provide or configure the room-sharing/separation policy; missing policy configuration must be clearly indicated.
- Select First-Fit or DSatur for initial scheduling.
- Configure the DSatur search-node limit.
- Configure soft-objective weights and thresholds for S1–S5.
- Enable or disable Simulated Annealing after successful DSatur scheduling.
- Configure Simulated Annealing parameters and random seed.

### Results Section

The application should display:

- Scheduling status, distinguishing `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`.
- Examination timetable grouped by timeslot, cohort, and section.
- Cohort synchronization information.
- Examination room allocations, including multiple rooms and student/roster counts.
- Room occupancy across shared rooms and usable capacity usage.
- Independent validation report with violations and affected identifiers.
- Initial, current, best-so-far, and final objective cost components and total.
- Execution time and search effort.
- Optimization history.
- Room utilization, fragmentation, rooms used, and timeslots used.

The application must clearly distinguish the current Simulated Annealing cost from the best-so-far cost.

### Evaluation Section

The application should display:

- Conflict graph and problem-preparation statistics.
- Algorithm comparison tables and charts.
- Repeated-experiment statistics across seeds.
- Objective component comparisons, room utilization, cohort fairness, student gaps, fragmentation, and compactness.
- Validation status for every compared result.

### Export

Users shall be able to export timetable and evaluation data in JSON and CSV formats. Exported results should include configuration and policy settings needed to interpret them, including usable-capacity factor, objective weights/thresholds, and algorithm parameters.

## 7.16 Future Interface Migration

A future version may replace Streamlit with a React/TypeScript frontend and FastAPI backend.

The scheduling engine, problem preparation, constraint engine, room allocation engine, algorithms, optimization engine, independent validator, and evaluation logic must remain reusable. Migration may require changes to serialization, API contracts, and application integration, but should not require rewriting the core algorithms.
