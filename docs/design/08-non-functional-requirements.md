# 8. Non-Functional Requirements

## 8.1 Correctness

**NFR-01:** Every timetable reported as feasible must satisfy all hard constraints H1–H14.

**NFR-02:** The system must independently validate generated and optimized timetables against the original input and policies.

**NFR-03:** Objective-function calculations must be deterministic for identical timetable data, configuration, weights, and thresholds.

**NFR-04:** Temporal feasibility must use actual calendar datetimes, not timeslot identifiers alone.

**NFR-05:** Room capacity checks must aggregate occupancy across all simultaneous examinations and sections against usable capacity using actual overlapping intervals.

**NFR-05.1:** Room availability must use explicit `available_intervals` datetime windows (`null` unrestricted, empty unavailable) whose union covers the complete examination interval; overlapping timeslot IDs must not transfer availability, and temporal/occupancy validation must use actual datetimes.

**NFR-05.2:** Referenced TimePeriods must not be silently changed while referenced; changed intervals require new TimePeriod IDs, and exports must preserve resolved timeslot/period intervals for reproducibility.

**NFR-05.3:** Structural validation errors must be distinguished from semantic policy violations, including official cross-cohort enrollment violations and missing/unverifiable policy checks. Zero-enrollment examinations are valid input and must be reported explicitly rather than treated as errors or given invented allocations.

## 8.2 Modularity

**NFR-06:** The scheduling engine must remain independent of Streamlit.

**NFR-07:** Domain models/policies, data loading/validation/export/synthetic and benchmark dataset generation, problem preparation/indexes, graph construction/metrics, constraint checking, room allocation, scheduling orchestration/algorithms, optimization, independent validation, evaluation/reporting (including benchmark harness), services, infrastructure configuration, and UI must have separate responsibilities.

**NFR-08:** Core algorithms and engine components must not contain presentation-layer behavior or import UI libraries.

**NFR-09:** The room allocation engine must be a dedicated reusable component, not duplicated separately inside each algorithm; it must support multi-room/shared-room allocation, explicit availability semantics, actual-interval occupancy aggregation, policy-unavailable outcomes, and rollback.

**NFR-10:** The independent validator must not rely on feasibility state, cached allocation/occupancy state, or flags produced by the algorithms.

## 8.3 Configurability

**NFR-11:** The usable-capacity factor must be configurable with default `0.5`, applied as `floor(physical_capacity * factor)`.

**NFR-12:** The room-sharing/separation policy must be configurable and replaceable without rewriting algorithms.

**NFR-13:** Soft-objective weights and thresholds, DSatur search limits, Simulated Annealing parameters, and random seeds must be configurable and recorded with results.

**NFR-14:** Section counts, section sizes, usable capacities, weights, thresholds, and policies must not be hardcoded.

## 8.4 Maintainability

**NFR-15:** Python code should follow established Python conventions.

**NFR-16:** Public functions and important algorithmic operations should have type annotations.

**NFR-17:** Complex constraints, temporal calculations, room allocation logic, and algorithms should include explanatory documentation.

**NFR-18:** The implementation should avoid unnecessary duplication, hidden global state, and speculative abstractions.

**NFR-19:** Policy and constraint definitions should have a single authoritative implementation in the constraint engine, mirrored independently in the validator.

## 8.5 Performance

**NFR-20:** The system should support small and medium-sized academic scheduling datasets.

**NFR-21:** Algorithm execution time, memory where practical, search nodes, and optimization effort should be measurable.

**NFR-22:** The implementation should use appropriate data structures and indexes for graph operations, temporal compatibility, enrollment lookup, candidate generation, and room occupancy.

**NFR-23:** The system must not claim polynomial-time complexity for the complete scheduling problem. Worst-case search may be exponential.

**NFR-24:** Performance targets should be established from actual benchmark datasets and measured results, not unsupported assumptions.

## 8.6 Reproducibility

**NFR-25:** Randomized algorithms must support explicit random seeds.

**NFR-26:** Experiment records must include dataset identification, algorithm, configuration, policy values, weights/thresholds, search parameters, seed, and software environment.

**NFR-27:** Deterministic tie-breaking should be used wherever practical, including candidate ordering and identical-cost selection.

**NFR-28:** Given identical input, configuration, policies, random seed, and software environment, the optimizer should produce reproducible results.

## 8.7 Reliability

**NFR-29:** Invalid inputs must be rejected with useful error messages; structural validation errors must be distinguished from semantic scheduling difficulties.

**NFR-30:** An optimization failure must not destroy or invalidate an existing feasible timetable.

**NFR-31:** Search-limit exhaustion and non-exhaustive heuristic failures must be distinguishable from proven infeasibility.

**NFR-32:** Missing or invalid policy configuration, such as an unspecified room-sharing/separation policy where required, must be reported explicitly rather than silently substituted with an invented rule or claimed as verified.

**NFR-33:** Room allocation and backtracking failures must leave search state restored and must not produce partial feasible results.

**NFR-33.1:** JSON/CSV serialization and export responsibilities must remain in `data/` (`data/exporter.py`), while `infrastructure/` remains focused on technical configuration; exporting must preserve resolved timeslot/period intervals and policy/configuration metadata needed for reproducibility.

## 8.8 Testability

**NFR-34:** Core algorithms, constraints, room allocation, validation, and evaluation must be testable independently of Streamlit.

**NFR-35:** Major components must have unit tests, including boundary conditions for actual-datetime gaps and usable capacity.

**NFR-36:** Important workflows must have integration tests, including cohort synchronization, multi-room allocation, shared rooms, and independent validation.

## 8.9 Usability

**NFR-37:** The interface should provide understandable error messages and clearly expose statuses, policy assumptions, and configuration values.

**NFR-38:** Configuration should expose meaningful parameters without requiring users to understand implementation details.

**NFR-39:** Generated timetables, room allocations, occupancy, validation results, and evaluation results should be visually understandable.

## 8.10 Security and Data Integrity

**NFR-40:** Uploaded JSON/CSV data must be treated as untrusted input and validated for structure, types, references, ranges, and sizes.

**NFR-41:** The system must not execute uploaded content or use unsafe deserialization such as `eval()` or `exec()` on user input.

**NFR-42:** Example data should be synthetic or anonymized; unnecessary logging of student data should be avoided.

## 8.11 Dependency Management and Scope Discipline

**NFR-43:** Dependencies must be declared in `pyproject.toml` and the lockfile maintained consistently.

**NFR-44:** External libraries must not replace the required First-Fit, DSatur-based construction, or Simulated Annealing implementations.

**NFR-45:** The initial implementation must avoid unnecessary databases, backend APIs, distributed systems, microservices, and infrastructure while preserving future React/FastAPI compatibility.

**NFR-46:** Existing modules from the earlier one-room/non-overlapping-timeslot design must be migrated deliberately rather than combined with conflicting new rules.

**NFR-47:** Cross-cohort enrollment validation must be classified as a semantic enrollment-policy violation, not a structural reference error; the official reject policy must be clearly represented and legacy exception settings reconciled, with zero-enrollment examinations accepted and reported explicitly.
