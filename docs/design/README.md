# Project Documentation

## University Examination Timetabling and Optimization System

This directory contains the authoritative project documentation.

The project develops a resource-constrained university examination timetabling system using graph-coloring heuristics and metaheuristic optimization.

## Documentation Index

| File | Responsibility |
|---|---|
| `01-introduction-and-scope.md` | Project purpose, objectives, scope, terminology |
| `02-overall-system-description.md` | Product perspective, users, operating environment |
| `03-functional-requirements.md` | Functional requirements and system capabilities |
| `04-data-model-and-input-specification.md` | Domain entities, JSON schema, input validation |
| `05-scheduling-constraints-and-objective.md` | Hard constraints, soft constraints, objective function |
| `06-algorithm-specifications.md` | First-Fit, DSatur, backtracking, Simulated Annealing |
| `07-system-architecture-and-ui.md` | Architecture, modules, technology stack, UI requirements |
| `08-non-functional-requirements.md` | Quality attributes and engineering constraints |
| `09-testing-and-acceptance-criteria.md` | Testing strategy, test cases, acceptance criteria |
| `10-evaluation-and-experimental-methodology.md` | Algorithm comparison and experimental design |
| `11-implementation-roadmap.md` | Development phases and deliverables |
| `12-risks-limitations-and-future-work.md` | Known limitations, risks, future enhancements |

## Technology Decisions

- **Language:** Python
- **User interface:** Streamlit
- **Data models and validation:** Pydantic
- **Testing:** pytest
- **Visualization:** Plotly
- **Dependency management:** uv
- **Input:** JSON
- **Output:** JSON and CSV
- **Version control:** Git

The initial implementation does not require a database or a separate backend API.

## Core Algorithms

The system will implement these algorithms directly:

1. First-Fit as the baseline scheduling algorithm.
2. Room-aware DSatur with bounded backtracking for initial timetable generation.
3. Simulated Annealing for improving a feasible DSatur timetable.

External optimization libraries must not replace these core implementations.

## Documentation Authority

These documents collectively define the initial project requirements and design.

If a design change becomes necessary, update the relevant document rather than silently changing the implementation.

Requirements that are explicitly configurable must remain configurable in the implementation.

## Initial Scope

The initial version assigns exactly one room to each examination. It uses fixed, non-overlapping timeslots, and examinations start at the beginning of their assigned timeslot.

Multiple-room examinations and arbitrary start times are outside the initial scope.