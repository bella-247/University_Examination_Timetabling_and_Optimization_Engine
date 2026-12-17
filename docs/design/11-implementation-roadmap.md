# 11. Implementation Roadmap

## 11.1 Development Strategy

The system shall be implemented incrementally.

Each phase must produce a working, testable component before the next major phase begins.

The project should prioritize algorithmic correctness before interface polish.

## Phase 1: Project Foundation

### Tasks

- Initialize the Python project.
- Configure uv.
- Configure dependencies.
- Establish the initial package structure.
- Define domain models.
- Define the JSON input contract.
- Implement input validation.
- Create sample datasets.

### Deliverable

A working input-loading and validation module.

### Completion Criteria

- Valid datasets can be loaded.
- Invalid datasets are rejected.
- Domain entities are represented by structured models.
- Unit tests pass.

## Phase 2: Conflict Graph

### Tasks

- Derive enrollment mappings.
- Construct the weighted conflict graph.
- Implement adjacency operations.
- Calculate graph statistics.
- Test graph construction.

### Deliverable

A correct conflict graph module.

### Completion Criteria

- Vertices match examinations.
- Edges match shared-student conflicts.
- Edge weights match shared enrollment counts.
- Graph statistics are correct.

## Phase 3: Initial Scheduling

### Tasks

- Implement First-Fit.
- Implement DSatur selection.
- Implement saturation-degree calculation.
- Implement room feasibility.
- Implement candidate ordering.
- Implement bounded backtracking.
- Implement rollback.
- Implement independent timetable validation.

### Deliverable

A working initial timetable generator.

### Completion Criteria

- First-Fit follows its greedy specification.
- DSatur follows its selection rules.
- Room and timeslot constraints are respected.
- Backtracking restores state correctly.
- Generated schedules pass independent validation.

## Phase 4: Objective Function

### Tasks

- Implement consecutive-exam penalties.
- Implement excessive-gap penalties.
- Implement daily-load penalties.
- Implement configurable weights.
- Implement the combined objective function.

### Deliverable

A tested timetable evaluation module.

### Completion Criteria

All penalty calculations match manually verified examples.

## Phase 5: Simulated Annealing

### Tasks

- Define immutable or safely isolated solution states.
- Implement single-exam moves.
- Implement two-exam swaps.
- Implement candidate feasibility checks.
- Implement acceptance probability.
- Implement geometric cooling.
- Implement best-solution preservation.
- Implement optimization history.

### Deliverable

A working Simulated Annealing optimizer.

### Completion Criteria

- Feasible initial solutions remain feasible.
- Infeasible candidates are rejected.
- Best solution is preserved.
- Random seeds work reproducibly.
- Unit and integration tests pass.

## Phase 6: Experimental Evaluation

### Tasks

- Implement performance measurement.
- Implement algorithm comparison.
- Generate synthetic datasets.
- Run repeated SA experiments.
- Calculate summary statistics.
- Record experiment configurations.

### Deliverable

A working evaluation and comparison module.

### Completion Criteria

Results can be reproduced and compared across algorithms.

## Phase 7: Streamlit Interface

### Tasks

- Implement dataset upload.
- Add sample dataset selection.
- Display dataset statistics.
- Add algorithm selection and configuration.
- Display scheduling results.
- Display validation reports.
- Add timetable visualization.
- Add graph visualization.
- Add evaluation charts.
- Add JSON and CSV export.

### Deliverable

A complete interactive application.

### Completion Criteria

Users can execute the supported scheduling workflow without interacting with the command line.

## Phase 8: Final Verification and Documentation

### Tasks

- Run the complete test suite.
- Test realistic datasets.
- Test edge cases.
- Profile algorithm performance.
- Document algorithm complexity and limitations.
- Document experimental results.
- Finalize the README and technical documentation.

### Deliverable

A tested and documented initial release.

## 11.2 Development Rules

- Do not implement all phases at once.
- Do not introduce unnecessary abstractions before their need is established.
- Test each algorithmic component independently.
- Keep the UI separate from the scheduling engine.
- Record design decisions that affect correctness.
- Update documentation when approved requirements change.