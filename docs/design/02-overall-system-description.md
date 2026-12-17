# 2. Overall System Description

## 2.1 Product Perspective

The system is a standalone examination timetabling and optimization application.

It will provide an interactive web interface while keeping the scheduling engine independent of the presentation layer.

The core engine must be reusable through a future interface such as React with a FastAPI backend without requiring the scheduling algorithms to be rewritten.

## 2.2 Main System Capabilities

The system will provide the following capabilities:

1. Dataset upload and validation.
2. Dataset statistics.
3. Conflict graph construction.
4. Initial timetable generation.
5. Timetable optimization.
6. Independent timetable validation.
7. Algorithm performance evaluation.
8. Result visualization.
9. Timetable and report export.

## 2.3 Intended Users

### University Scheduling Personnel

Users responsible for generating and reviewing examination timetables.

### Academic Evaluators

Users interested in examining the algorithms, constraints, and experimental results.

### Developers

Users maintaining, testing, and extending the application.

The application should not require users to understand graph theory or optimization algorithms to operate its basic functionality.

## 2.4 Operating Environment

| Component | Technology |
|---|---|
| Programming language | Python 3 |
| UI framework | Streamlit |
| Data validation | Pydantic |
| Testing | pytest |
| Visualization | Plotly |
| Data analysis | pandas and NumPy where useful |
| Dependency management | uv |
| Input format | JSON |
| Output formats | JSON and CSV |
| Version control | Git |

The exact Python and dependency versions must be pinned in the project configuration.

## 2.5 System Workflow

The overall workflow is:

1. User uploads a dataset or selects an example.
2. The system validates the dataset.
3. The system displays dataset statistics.
4. The system constructs the conflict graph.
5. The user selects an initial scheduling algorithm.
6. The selected algorithm attempts to generate a timetable.
7. The independent validator checks the result.
8. If DSatur produces a feasible timetable, the user may run Simulated Annealing.
9. The optimized timetable is independently validated.
10. The system calculates evaluation metrics.
11. The system displays and exports results.

## 2.6 Scheduling Outcomes

The system must distinguish between different outcomes.

| Status | Meaning |
|---|---|
| `SCHEDULED` | A complete feasible timetable was found |
| `INFEASIBLE` | Complete search established that no feasible timetable exists |
| `SEARCH_LIMIT_REACHED` | Search stopped at its configured limit |
| `INVALID_INPUT` | The dataset failed validation |
| `ERROR` | An unexpected execution failure occurred |

A heuristic failure or search-limit exhaustion must not be reported as proof of infeasibility.

## 2.7 Important Assumptions

- Student enrollment information is supplied as input.
- Student enrollment records are the authoritative source of examination enrollment.
- Every examination must be scheduled exactly once.
- Every examination uses exactly one room.
- Timeslots are fixed and non-overlapping.
- Examinations start at the beginning of their assigned timeslot.
- Rooms cannot host two examinations in the same timeslot.
- The system operates on a single dataset at a time in the initial version.
- No database is required for the initial implementation.