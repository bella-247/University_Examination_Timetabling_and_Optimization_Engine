# 2. Overall System Description

## 2.1 Product Perspective

The system is a standalone examination timetabling and optimization application.

It provides an interactive web interface while keeping the scheduling engine independent of the presentation layer. Domain models, problem preparation, constraint checking, room allocation, scheduling algorithms, optimization, validation, and evaluation must remain outside the UI.

This separation allows the core engine to be reused through a future interface such as React with a FastAPI backend without rewriting the scheduling algorithms.

## 2.2 Main System Capabilities

The system provides the following capabilities:

1. Dataset upload and validation for departments, sections, students, examinations, rooms, time periods, and timeslots.
2. Derivation of cohorts, section membership summaries, and enrollment relationships.
3. Dataset and cohort statistics.
4. Problem preparation and weighted conflict graph construction.
5. Hard-constraint and temporal feasibility checking.
6. Dedicated room allocation for single-room and multi-room examinations.
7. Initial timetable generation using First-Fit or room-aware DSatur with bounded backtracking.
8. Timetable optimization using Simulated Annealing.
9. Independent timetable validation against hard constraints H1–H14.
10. Evaluation of soft objectives S1–S5 and combined objective C(S).
11. Algorithm performance comparison and repeated-seed experiments.
12. Result visualization and JSON/CSV export.

## 2.3 Intended Users

### University Scheduling Personnel

Users responsible for generating, reviewing, and exporting examination timetables.

### Academic Evaluators

Users interested in examining the algorithms, constraints, objective functions, and experimental results.

### Developers

Users maintaining, testing, and extending the application.

The application should not require users to understand graph theory or optimization algorithms to operate its basic functionality, but it should make configuration assumptions and policies visible.

## 2.4 Operating Environment

| Component | Technology |
|---|---|
| Programming language | Python 3, pinned as specified in `pyproject.toml` |
| UI framework | Streamlit |
| Data validation | Pydantic |
| Testing | pytest |
| Visualization | Apache ECharts via `st.echarts_chart` |
| Data analysis | pandas and NumPy where useful |
| Dependency management | uv |
| Input format | JSON |
| Output formats | JSON and CSV |
| Version control | Git |

The exact Python and dependency versions must be pinned in project configuration and the lockfile maintained.

## 2.5 System Workflow

The overall workflow is:

1. The user uploads a JSON dataset or generates a synthetic demo dataset.
2. The system validates the dataset and its references.
3. The system constructs domain data and derives cohorts, sections, and enrollment mappings.
4. The system displays dataset, cohort, section, room, and examination statistics.
5. The system prepares the problem: temporal data, indexes, and the weighted conflict graph.
6. The user configures policy and algorithm settings, including usable-capacity factor, room-sharing policy, soft-objective weights, search limits, and Simulated Annealing parameters.
7. The user selects First-Fit or DSatur as the initial scheduling algorithm.
8. The selected algorithm attempts to construct a timetable and allocate rooms.
9. The system reports the scheduling status and independently validates the result.
10. If DSatur produces a feasible timetable, the user may run Simulated Annealing.
11. The optimized timetable is independently validated.
12. The system calculates soft-objective components, combined cost, and evaluation metrics.
13. The system displays and exports results.

## 2.6 Scheduling Outcomes

The system must distinguish between scheduling outcomes:

| Status | Meaning |
|---|---|
| `SCHEDULED` | A complete feasible timetable was found |
| `INFEASIBLE` | Exhaustive search established that no feasible timetable exists |
| `SEARCH_LIMIT_REACHED` | Search stopped at a configured limit, or a non-exhaustive heuristic stopped, without proving either outcome |

Validation and execution errors are reported separately from scheduling outcomes (for example, `INVALID_INPUT` and `ERROR`). They must not be confused with a completed scheduling search.

A heuristic failure or search-limit exhaustion must never be reported as proof of infeasibility. In particular, a First-Fit dead end is a non-exhaustive failure and must not be labelled `INFEASIBLE`.

## 2.7 Important Assumptions

- Student enrollment records (`Student.exam_ids`) are the authoritative source of examination enrollment; examination enrollment is derived from them.
- Each student belongs to exactly one section. Each section belongs to one department and one academic year; cohorts are derived as `(department, academic_year)`.
- Under the official enrollment policy, students enroll only in examinations of their section-derived cohort; cross-cohort enrollment is rejected and reported as a semantic enrollment-policy issue distinct from structural reference errors. No exception toggle is provided; legacy settings are ignored on reconciliation.
- Examinations with zero enrolled students remain schedulable with an empty allocation set and must be explicitly reported in summaries, results, evaluation metrics, UI, and exports.
- Section counts and section sizes are input-dependent and must not be hardcoded.
- All sections belonging to the same cohort take the examination's logical examination at the same time; each logical examination has one timeslot assignment and may have multiple room allocations.
- Every enrolled student is allocated to exactly one room for each examination.
- Rooms may host multiple sections and multiple examinations simultaneously only when usable capacity and the configured room-sharing/separation policy are satisfied; blanket room exclusivity does not apply.
- Room usable capacity is derived as `floor(physical_capacity * factor)` with configurable factor defaulting to `0.5`; this limits total room occupancy across all simultaneous allocations over actual intervals.
- Timeslots are defined by a date and a TimePeriod, map to actual calendar intervals, may skip dates, and may overlap; feasibility uses actual intervals rather than slot identifiers.
- Referenced TimePeriods are treated as immutable in the recommended initial design; changing a period interval requires a new TimePeriod ID, and exports include resolved intervals for reproducibility.
- `available_intervals` defines explicit actual datetime room availability windows (`null` unrestricted, empty none, otherwise the complete examination interval must be covered by the union of listed windows); availability permission never transfers from an overlapping timeslot, and actual intervals govern occupancy/overlap/validation.
- An examination starts at the start of its assigned timeslot's TimePeriod, and its duration must fit inside that timeslot.
- The two-hour minimum break is a hard constraint evaluated using actual examination start and end datetimes.
- Soft objectives are configurable and lower objective cost represents better quality; they never override hard constraints.
- The exact physical separation/integrity policy for shared rooms is not specified yet and remains an unresolved university policy. The architecture uses a configurable policy abstraction; missing or unverifiable policy information must be reported explicitly without invented rules.
- The system operates on one dataset at a time in the initial version.
- No database or backend API is required for the initial implementation.
