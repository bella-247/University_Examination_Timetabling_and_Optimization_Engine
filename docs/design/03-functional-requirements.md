# 3. Functional Requirements

This document defines the observable capabilities the system must provide.

## 3.1 Input Management

### FR-01: JSON Dataset Upload

The system shall allow users to upload a JSON file containing students, examinations, rooms, and timeslots.

### FR-02: Dataset Validation

The system shall validate uploaded datasets before scheduling.

It shall detect:

- Missing required fields.
- Invalid data types.
- Duplicate identifiers.
- Invalid entity references.
- Invalid examination durations.
- Invalid room capacities.
- Invalid timeslot definitions.
- Invalid enrollment relationships.
- Invalid eligibility references.

The system shall provide meaningful validation errors.

### FR-03: Sample Dataset

The system shall provide at least one sample dataset.

### FR-04: Dataset Statistics

The system shall display:

- Number of students.
- Number of examinations.
- Number of rooms.
- Number of timeslots.
- Total student-examination enrollments.
- Number of conflict edges.
- Conflict graph density.

## 3.2 Conflict Graph

### FR-05: Conflict Graph Construction

The system shall construct an undirected weighted conflict graph.

Each examination shall be represented by a vertex.

Two examinations shall share an edge if at least one student is enrolled in both.

The edge weight shall equal the number of shared students.

### FR-06: Graph Statistics

The system shall calculate:

- Number of vertices.
- Number of edges.
- Vertex degrees.
- Maximum degree.
- Average degree.
- Graph density.
- Edge weights.

### FR-07: Graph Visualization

The system should provide a visualization of the conflict graph.

## 3.3 Initial Timetable Generation

### FR-08: First-Fit

The system shall implement First-Fit as a baseline algorithm.

It shall:

1. Process examinations in stable input order.
2. Examine timeslots chronologically.
3. Find a feasible room for the examination.
4. Assign the first feasible timeslot-room combination.
5. Stop and report failure if an examination cannot be assigned.

First-Fit shall not perform backtracking.

### FR-09: DSatur

The system shall implement room-aware DSatur.

It shall:

1. Select the unassigned examination with the highest saturation degree.
2. Break ties using graph degree.
3. Break remaining ties using stable examination ID ordering.
4. Generate feasible timeslot-room combinations.
5. Order candidates using incremental soft cost and room suitability.
6. Explore alternatives using bounded backtracking.

### FR-10: Saturation Degree

Saturation degree shall be the number of distinct timeslots assigned to neighboring examinations.

\[
SD(v)=|\{Slot(u):u\in N(v),u\text{ assigned}\}|
\]

Edge weights shall not be summed when calculating standard saturation degree.

### FR-11: Room-Aware Assignment

A room shall be considered feasible only if:

- Its capacity is sufficient.
- It is available in the selected timeslot.
- It is not already occupied in that timeslot.

Each examination shall use exactly one room.

### FR-12: Bounded Backtracking

DSatur shall support configurable bounded backtracking.

It shall:

- Undo previous assignments when necessary.
- Explore alternative feasible assignments.
- Track search nodes.
- Respect a configurable search limit.
- Distinguish exhaustive infeasibility from search-limit exhaustion.

## 3.4 Timetable Optimization

### FR-13: Simulated Annealing

The system shall implement Simulated Annealing to improve a feasible DSatur timetable.

### FR-14: Feasible Initial Solution

The optimizer shall accept only an independently validated feasible initial timetable.

### FR-15: Neighborhood Operations

The optimizer shall support:

- Moving one examination to another feasible timeslot and room.
- Swapping the timeslot assignments of two examinations and establishing feasible room assignments.

### FR-16: Feasibility Preservation

The optimizer shall reject candidate solutions violating any hard constraint.

### FR-17: Acceptance Probability

For candidate cost difference:

\[
\Delta=C(S_{candidate})-C(S_{current})
\]

The optimizer shall:

- Always accept candidates with \(\Delta\leq0\).
- Accept candidates with \(\Delta>0\) with probability \(e^{-\Delta/T}\).

### FR-18: Cooling

The optimizer shall use geometric cooling:

\[
T_{next}=\alpha T_{current}
\]

where \(0<\alpha<1\).

### FR-19: Best Solution Preservation

The optimizer shall maintain separate current and best solutions.

The best solution shall only be replaced by a better feasible solution.

### FR-20: Optimization Configuration

The system shall support configurable:

- Initial temperature.
- Minimum temperature.
- Cooling rate.
- Iterations per temperature.
- Maximum iterations.
- Random seed.

Initial defaults:

| Parameter | Default |
|---|---:|
| Initial temperature | 100 |
| Minimum temperature | 0.1 |
| Cooling rate | 0.95 |
| Iterations per temperature | 500 |
| Maximum iterations | 50,000 |

### FR-21: Optimization History

The optimizer shall record:

- Iteration number.
- Current cost.
- Best-so-far cost.
- Temperature.
- Accepted moves.
- Rejected infeasible candidates.

## 3.5 Validation

### FR-22: Independent Validation

The system shall independently validate every generated and optimized timetable.

### FR-23: Validation Report

The validator shall report:

- Feasibility status.
- Number of hard-constraint violations.
- Violation categories.
- Affected examination identifiers.
- Relevant room and timeslot identifiers.

## 3.6 Evaluation and Export

### FR-24: Soft-Constraint Evaluation

The system shall calculate all defined soft-constraint penalties and the combined objective cost.

### FR-25: Algorithm Comparison

The system shall compare:

1. First-Fit.
2. DSatur.
3. DSatur + Simulated Annealing.

### FR-26: Performance Metrics

The system shall calculate:

- Hard-constraint violations.
- Soft-constraint cost.
- Number of timeslots used.
- Execution time.
- Room utilization.
- Constructor search effort.
- SA iteration count.
- Improvement percentage when defined.

### FR-27: Repeated Experiments

The system shall support repeated SA experiments using different random seeds.

It should report mean, minimum, maximum, and standard deviation of final costs.

### FR-28: Visualization

The system should provide timetable views, charts, and algorithm comparison tables.

### FR-29: Export

The system shall support timetable and evaluation-result exports in JSON and CSV formats.