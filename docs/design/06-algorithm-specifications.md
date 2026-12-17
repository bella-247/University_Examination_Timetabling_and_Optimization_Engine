# 6. Algorithm Specifications

## 6.1 Overview

The system implements three principal algorithms:

1. First-Fit.
2. Room-aware DSatur with bounded backtracking.
3. Simulated Annealing.

The algorithms operate on the same domain model and hard-constraint definitions.

## 6.2 Conflict Graph Construction

The examination conflict graph is an undirected weighted graph:

\[
G=(V,E,W)
\]

Where:

- \(V\) contains examinations.
- \(E\) contains conflict relationships.
- \(W\) contains edge weights.

For examinations \(i\) and \(j\):

\[
w(i,j)=|Students(i)\cap Students(j)|
\]

An edge exists if:

\[
w(i,j)>0
\]

Each vertex represents one examination.

Each edge represents a shared-student conflict.

The graph implementation should support efficient adjacency lookup, degree calculation, and edge-weight access.

### Complexity Considerations

Let:

- \(N\) be the number of students.
- \(K\) be the average number of examinations per student.
- \(V\) be the number of examinations.
- \(E\) be the number of conflict edges.

Building conflicts by generating pairs of examinations for each student requires approximately:

\[
O\left(\sum_{s=1}^{N}k_s^2\right)
\]

where \(k_s\) is the number of examinations taken by student \(s\).

With an adjacency-list representation, graph storage is:

\[
O(V+E)
\]

These are expected structural bounds for the described construction, excluding implementation-specific sorting and validation overhead.

## 6.3 First-Fit

### Purpose

First-Fit is the baseline algorithm.

It provides a simple reference for evaluating DSatur.

### Procedure

For each examination in stable input order:

1. Iterate through timeslots chronologically.
2. Check examination eligibility.
3. Check examination duration.
4. Check student conflicts.
5. Find an available room with sufficient capacity.
6. Assign the first feasible timeslot-room combination.
7. If none exists, report scheduling failure.

### Room Selection

Among suitable rooms, choose the smallest room that can accommodate the examination.

### Backtracking

First-Fit does not backtrack.

### Limitation

Its result depends on examination ordering and earlier greedy assignments.

Failure to find a timetable does not prove infeasibility.

## 6.4 DSatur

### Purpose

DSatur generates an initial timetable by prioritizing examinations that are most constrained by already scheduled neighboring examinations.

### Saturation Degree

\[
SD(v)=|\{Slot(u):u\in N(v),u\text{ assigned}\}|
\]

The saturation degree counts distinct neighboring timeslots.

It does not sum conflict edge weights.

### Selection Rules

Select the unassigned examination with:

1. Highest saturation degree.
2. Highest graph degree when saturation degrees tie.
3. Stable examination ID ordering when both values tie.

### Feasible Assignment

An assignment is a pair:

\[
(e,t,r)
\]

where:

- \(e\) is an examination.
- \(t\) is a timeslot.
- \(r\) is a room.

A candidate is feasible only when:

- No conflicting examination uses \(t\).
- The examination is eligible for \(t\).
- The duration fits \(t\).
- The room is available in \(t\).
- The room has sufficient capacity.
- The room is not occupied in \(t\).

### Candidate Ordering

Order feasible candidates using:

1. Lower incremental soft-constraint cost.
2. Better room capacity fit.
3. Chronological timeslot ordering.
4. Stable room identifier ordering.

The exact tie-breaking implementation must be deterministic.

### Bounded Backtracking

DSatur shall explore alternative assignments when a greedy choice leads to a dead end.

The search must maintain enough state to restore:

- Examination assignments.
- Timeslot occupancy.
- Room occupancy.
- Any cached constraint information.

When an assignment is undone, all associated state changes must also be undone.

### Search Outcomes

- Complete feasible schedule found.
- Search space exhausted with no solution.
- Search limit reached before completion.

These outcomes must be reported distinctly.

### Complexity

Ordinary DSatur graph coloring can be implemented with different data structures and has different complexity bounds.

This system also includes resource feasibility and bounded backtracking.

Therefore, the complete constructor must not be assigned the complexity of ordinary DSatur without qualification.

Its worst-case search behavior can be exponential.

The actual runtime and search-node count must be measured experimentally.

## 6.5 Simulated Annealing

### Purpose

Simulated Annealing attempts to reduce soft-constraint cost while preserving timetable feasibility.

It starts from a feasible DSatur timetable.

### Solution Representation

Each examination assignment contains:

- Examination ID.
- Timeslot ID.
- Room ID.

### Current and Best Solutions

The optimizer maintains:

- `current_solution`: the state currently being explored.
- `best_solution`: the best feasible state found.

A worse candidate may become the current solution but must not replace the best solution.

### Neighborhood Operations

#### Operation A: Single-Examination Move

Select one examination and attempt to assign it to another feasible timeslot-room combination.

#### Operation B: Two-Examination Swap

Select two examinations and exchange their timeslot assignments.

After the exchange, room assignments must be found that satisfy all hard constraints.

### Candidate Feasibility

The initial implementation uses feasible-only moves.

For every candidate:

1. Generate a candidate without mutating the current or best solution.
2. Check affected hard constraints.
3. Reject the candidate if it is infeasible.
4. Calculate its objective cost if feasible.
5. Evaluate the acceptance rule.
6. Commit the candidate only if accepted.

### Acceptance Rule

\[
\Delta=C(S_{candidate})-C(S_{current})
\]

\[
P(accept)=
\begin{cases}
1 & \Delta\leq0\\
e^{-\Delta/T} & \Delta>0
\end{cases}
\]

### Cooling Schedule

\[
T_{next}=\alpha T_{current}
\]

where:

\[
0<\alpha<1
\]

### Initial Parameters

| Parameter | Default |
|---|---:|
| Initial temperature | 100 |
| Minimum temperature | 0.1 |
| Cooling rate | 0.95 |
| Iterations per temperature | 500 |
| Maximum iterations | 50,000 |

### Termination

Terminate when:

- Minimum temperature is reached.
- Maximum iteration count is reached.
- Another configured termination condition is satisfied.

### Reproducibility

All randomized operations must use a controlled random-number generator initialized with the configured seed.

### Known Limitation

Feasible-only moves may restrict the reachable search space.

The optimizer is not guaranteed to reach a global optimum or even the best feasible solution.

### Complexity

The cost of Simulated Annealing depends on:

- Number of iterations.
- Candidate-generation cost.
- Feasibility-check cost.
- Objective-function evaluation cost.

The implementation should measure these operations separately where practical.

## 6.6 Algorithm Correctness Requirements

- Every algorithm must use the same hard-constraint definitions.
- Every complete result must be independently validated.
- Candidate generation must not mutate protected best-solution state.
- Backtracking must restore all modified state.
- Randomized behavior must support reproducibility.
- The system must not confuse heuristic failure with proven infeasibility.