# 8. Non-Functional Requirements

## 8.1 Correctness

**NFR-01:** Every timetable reported as feasible must satisfy all hard constraints.

**NFR-02:** The system must independently validate generated and optimized timetables.

**NFR-03:** Objective-function calculations must be deterministic for identical timetable data and configuration.

## 8.2 Modularity

**NFR-04:** The scheduling engine must remain independent of Streamlit.

**NFR-05:** Domain logic, algorithms, evaluation, and infrastructure must have separate responsibilities.

**NFR-06:** Core algorithms must not contain presentation-layer behavior.

## 8.3 Maintainability

**NFR-07:** Python code should follow established Python conventions.

**NFR-08:** Public functions and important algorithmic operations should have type annotations.

**NFR-09:** Complex algorithms should include explanatory documentation.

**NFR-10:** The implementation should avoid unnecessary duplication and abstractions.

## 8.4 Performance

**NFR-11:** The system should support small and medium-sized academic scheduling datasets.

**NFR-12:** Algorithm execution time should be measurable.

**NFR-13:** The implementation should use appropriate data structures for graph operations and scheduling state.

**NFR-14:** The system must not claim polynomial-time complexity for the complete scheduling problem.

No unsupported runtime guarantee is established in this initial specification. Performance targets should be based on actual benchmark datasets and measured results.

## 8.5 Reproducibility

**NFR-15:** Randomized algorithms must support explicit random seeds.

**NFR-16:** Experiment records should include algorithm parameters and dataset identification.

**NFR-17:** Deterministic tie-breaking should be used wherever practical.

Given identical input, configuration, random seed, and software environment, the optimizer should produce reproducible results.

## 8.6 Reliability

**NFR-18:** Invalid inputs must be rejected with useful error messages.

**NFR-19:** An optimization failure must not destroy an existing valid timetable.

**NFR-20:** Search-limit exhaustion must be distinguishable from proven infeasibility.

## 8.7 Testability

**NFR-21:** Core algorithms must be testable independently of Streamlit.

**NFR-22:** Major algorithmic components must have unit tests.

**NFR-23:** Scheduling workflows must have integration tests.

## 8.8 Usability

**NFR-24:** The interface should provide understandable error messages.

**NFR-25:** Algorithm configuration should expose meaningful parameters without requiring users to understand implementation details.

**NFR-26:** Generated timetables and evaluation results should be visually understandable.

## 8.9 Dependency Management

**NFR-27:** Dependencies must be declared in `pyproject.toml`.

**NFR-28:** The dependency lockfile should be maintained.

**NFR-29:** External libraries must not replace the required core algorithm implementations.

## 8.10 Scope Discipline

**NFR-30:** The initial implementation should avoid unnecessary databases, distributed systems, microservices, and infrastructure.

The priority is a correct, understandable, modular algorithmic system.