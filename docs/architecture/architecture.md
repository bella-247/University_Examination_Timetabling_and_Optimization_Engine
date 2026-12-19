# Architecture Summary

This is a concise navigation entry point, not a replacement for the authoritative design documents:

- [`docs/design/07-system-architecture-and-ui.md`](../design/07-system-architecture-and-ui.md) — authoritative architecture, module boundaries, target structure, UI requirements.
- [`docs/design/08-non-functional-requirements.md`](../design/08-non-functional-requirements.md) — quality attributes, modularity, determinism, reliability, testability.
- [`docs/requirements/SRS.md`](../requirements/SRS.md) — aligned Software Requirements Specification.

## System Flow

Streamlit UI calls application services. The services coordinate domain models/policies, dataset loading/validation/export, problem preparation, the weighted conflict graph, scheduling orchestration, optimization, independent validation, and evaluation/reporting. Technical configuration lives in `infrastructure/configuration.py`.

## Agreed Package Responsibilities

The target source organization is documented in §7.14 of document 07. Responsibilities are:

- `domain/` — entities, timetable/solution models, enums, policy abstractions (including room-sharing/separation policy).
- `data/` — JSON loading, validation, JSON/CSV export (`exporter.py`), synthetic sample generation.
- `preparation/` — enrollment and cohort indexes, room requirements, scheduling-ready problem construction including actual interval data.
- `graph/` — weighted conflict graph and graph metrics.
- `constraints/` — centralized H1–H14 feasibility engine for scheduling/optimization decisions.
- `allocation/` — reusable student-level room allocation engine, state, and results; actual-interval aggregate occupancy, availability, policy evaluation, rollback.
- `algorithms/` — First-Fit and DSatur strategies.
- `scheduling/` — scheduling orchestration, state, candidate generation.
- `optimization/` — Simulated Annealing, objective C(S), neighborhood moves, acceptance.
- `validation/` — independent final validator (`schedule_validator.py`).
- `evaluation/` — metrics, fairness, reporting.
- `services/` — application coordination.
- `infrastructure/` — technical configuration only.
- `ui/` — Streamlit navigation and components; never imported by core algorithms.

## Architecture Rules

- Core logic does not depend on Streamlit or UI state.
- Algorithm implementations do not duplicate room-allocation logic.
- Room allocation, capacity, and availability decisions use actual datetime intervals; timeslot ID equality is insufficient.
- Shared-room occupancy is aggregated over overlapping actual intervals; missing/unverifiable sharing policy is reported explicitly, never replaced with invented rules.
- The independent validator reconstructs intervals/occupancy and re-evaluates policies from original input without trusting algorithm feasibility flags or cached allocator state.
- JSON/CSV serialization and export belong to `data/exporter.py`; `infrastructure/` handles technical configuration.
- No database, backend API, microservices, or ML are required for the initial system.

## Repository Note

The current repository contains early scaffolding and many placeholder module files from an earlier one-room/non-overlapping-timeslot baseline. The graph metrics file is currently `graph/graph_metric.py` (singular), while the agreed target name is `graph/graph_metrics.py`; this is a non-functional naming difference and no source rename is implied. Implementation alignment proceeds incrementally per [`docs/design/11-implementation-roadmap.md`](../design/11-implementation-roadmap.md).

## Decision Status

See §12.11 of [`docs/design/12-risks-limitations-and-future-work.md`](../design/12-risks-limitations-and-future-work.md) for recommended initial decisions, proposed policies requiring university approval (cross-cohort enrollment default rejection), the unresolved physical room-sharing separation policy, and remaining open questions.
