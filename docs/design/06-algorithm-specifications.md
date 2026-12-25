# 6. Algorithm Specifications

## 6.1 Overview

The system implements three principal algorithms:

1. First-Fit as a deterministic baseline.
2. Room-aware DSatur with bounded backtracking for initial timetable generation.
3. Simulated Annealing for improving a feasible timetable.

All algorithms operate on the same domain model, problem preparation, hard constraints H1–H14, configurable room capacity/sharing policies, and soft objective C(S). Room allocation is provided by the dedicated reusable allocation engine shared by the scheduling and optimization components. First-Fit, DSatur, and Simulated Annealing must not contain separate room-allocation logic.

All temporal and room checks use actual calendar intervals. When different examinations share a room at overlapping intervals, algorithms use the configured room-sharing/separation policy interface; a missing or unverifiable policy is reported explicitly and never silently accepted or replaced with blanket exclusivity.

## 6.2 Problem Preparation and Conflict Graph

### Conflict Graph Construction

The examination conflict graph is an undirected weighted graph:

\[
G=(V,E,W)
\]

Where:

- \(V\) contains logical examinations.
- \(E\) contains conflict relationships.
- \(W\) contains edge weights.

For examinations \(i\) and \(j\):

\[
w(i,j)=|Students(i)\cap Students(j)|
\]

An edge exists when \(w(i,j)>0\). Each logical examination represents the common examination of its cohort, so cohort synchronization is inherent in the single exam vertex and its single scheduling assignment.

In addition to shared-student conflicts, problem preparation must record the temporal information needed to evaluate:

- Actual examination start and end datetimes for any assigned timeslot.
- Overlap of examinations taken by the same student.
- The minimum 120-minute break between chronologically consecutive examinations.
- Examination eligibility and duration feasibility.
- Timeslot intervals when timeslot definitions overlap.

Simple graph coloring with timeslot identifiers is insufficient because two different timeslot identifiers may overlap in actual time and because consecutive examinations require a minimum gap even when they do not overlap.

### Complexity Considerations

Let:

- \(N\) be the number of students.
- \(k_s\) be the number of examinations taken by student \(s\).
- \(V\) be the number of examinations.
- \(E\) be the number of conflict edges.

Constructing conflicts from student enrollment pairs requires approximately:

\[
O\left(\sum_{s=1}^{N} k_s^2\right)
\]

With adjacency lists, graph storage is \(O(V+E)\). Temporal compatibility and candidate indexes introduce additional preprocessing costs that must be measured and documented.

## 6.3 First-Fit

### Purpose

First-Fit is a simple deterministic baseline used to evaluate the effect of DSatur and Simulated Annealing.

### Procedure

Process examinations in stable input order. For each examination:

1. Iterate over timeslots in chronological order of actual start datetime.
2. Check examination eligibility and duration.
3. Check temporal feasibility against all already scheduled conflicting examinations, using actual datetimes for overlap and the two-hour minimum break.
4. Ask the room allocation engine to find a feasible allocation into one or more rooms satisfying H5–H14, usable capacity, room availability, actual-interval occupancy, and the shared-room policy.
5. Assign the first feasible timeslot and room-allocation combination.
6. If no feasible assignment exists, stop and report non-exhaustive failure.

Among feasible room allocations, selection must be deterministic and documented, preferring suitable capacity fit and stable room identifier ordering where applicable.

### Backtracking

First-Fit does not backtrack.

### Outcome

A dead end is a non-exhaustive greedy failure. It must be reported as `SEARCH_LIMIT_REACHED` with an explicit non-exhaustive/greedy-failure reason (or another explicitly documented non-proof failure reason under that outcome), never as `INFEASIBLE`. If failure is caused by missing/unverifiable room-sharing policy configuration, that configuration/policy limitation must be reported explicitly rather than presented as proof of infeasibility.

## 6.4 DSatur with Bounded Backtracking

### Purpose

DSatur generates an initial timetable by prioritizing examinations most constrained by already scheduled neighboring examinations, with room allocation integrated into candidate feasibility.

### Saturation Degree

\[
SD(v)=|\{Slot(u):u\in N(v),u\text{ assigned}\}|
\]

The saturation degree counts distinct timeslots assigned to neighboring examinations. It does not sum conflict edge weights.

Temporal incompatibility caused by overlapping intervals and the two-hour break is enforced during candidate feasibility; incompatible timeslots never become candidates. Saturation counts assigned neighbor timeslots only, so overlapping timeslot definitions can still understate actual temporal conflicts. The implemented temporal-aware DSatur combines candidate filtering with deterministic objective-based ordering rather than introducing a separate weighted saturation definition.

### Selection Rules

Select the unassigned examination with:

1. Highest saturation degree.
2. Highest graph degree when saturation degrees tie.
3. Stable examination identifier ordering when both values tie.

### Feasible Assignment

A candidate assignment consists of:

- One logical examination \(e\).
- One timeslot \(t\).
- A complete room allocation for \(e\) in \(t\), potentially across multiple rooms.

A candidate is feasible only when all hard constraints H1–H14 hold, including:

- Cohort synchronization and single examination assignment.
- Eligibility and duration.
- No actual-time overlap with any assigned examination taken by a shared student.
- At least 120 minutes between chronologically consecutive examinations of every shared student.
- Complete student-level room allocations with each student in exactly one room.
- Room `available_intervals` covering the complete examination interval (the union of explicit windows must cover it; `null` is unrestricted and an empty list is unavailable); availability does not propagate from an overlapping timeslot ID.
- Total room occupancy within usable capacity across all simultaneous examinations using actual overlapping intervals.
- Shared-room separation/integrity policy satisfied for different examinations sharing a room at overlapping intervals, or an explicit unverified-policy failure; no blanket room exclusivity.
- Valid references and allocation consistency.

### Candidate Ordering

Feasible candidates shall be ordered deterministically using:

1. Lower incremental soft-objective cost.
2. Better room capacity fit and lower unnecessary fragmentation.
3. Chronological timeslot ordering.
4. Stable room identifier ordering.

The implemented candidate ordering uses the total objective cost of the partial timetable after tentatively including the candidate (evaluated with the configured objective), then lower fragmentation (room count), lower capacity waste across allocations, chronological actual interval start, timeslot ID, and room allocation tuple. Candidate generation uses the shared room allocator with its deterministic BEST_FIT default, and DSatur enables objective ordering.

### Bounded Backtracking

DSatur shall explore alternative assignments when a greedy choice leads to a dead end. The search must maintain enough state to restore:

- Examination-to-timeslot assignments.
- Examination room allocations and student-to-room assignments.
- Room occupancy timelines, including shared occupancy and overlapping intervals.
- Cohort and section synchronization state.
- Any cached feasibility or incremental-cost information.

When an assignment is undone, all associated changes must be undone completely.

### Search Outcomes

- `SCHEDULED`: a complete feasible timetable was found.
- `INFEASIBLE`: exhaustive search established that no feasible timetable exists without hitting a search limit or being blocked by missing policy configuration.
- `SEARCH_LIMIT_REACHED`: the configured search-node limit was reached before proving either outcome, or a non-exhaustive heuristic/partial search stopped without proof.

These outcomes must be reported distinctly. Search-limit exhaustion and heuristic dead ends are never proof of infeasibility. A missing/unverifiable room-sharing policy is an explicit configuration/policy limitation, not evidence that the scheduling problem is infeasible.

### Complexity

The complete constructor is a DSatur-based search with temporal constraints, room allocation, and bounded backtracking. It must not be assigned the complexity of ordinary DSatur graph coloring without qualification. Worst-case search behavior can be exponential. Runtime, memory, and search-node counts must be measured experimentally.

## 6.5 Simulated Annealing

### Purpose

Simulated Annealing attempts to reduce soft-objective cost while preserving feasibility. It begins from an independently validated feasible timetable, normally produced by DSatur.

### Solution Representation

A solution contains:

- For each logical examination: exactly one assigned timeslot.
- For each examination: a list of room allocations.
- Each room allocation: one room identifier and the enrolled students assigned to that room.
- Derived occupancy state sufficient to check usable capacity and shared-room constraints.

### Current and Best Solutions

The optimizer maintains:

- `current_solution`: the state currently being explored.
- `best_solution`: the best feasible state found.

A worse feasible candidate may become the current solution but must never replace the best solution. Candidate construction must not mutate the current or best solutions through shared mutable state.

### Neighborhood Operations

The optimizer shall support candidate moves including:

1. **Timeslot change:** move one examination to another feasible timeslot and construct a feasible room allocation in that timeslot.
2. **Room reallocation:** keep the examination's timeslot and change its room allocation through the reusable room allocation engine, respecting availability, aggregate occupancy, and shared-room policy.
3. **Room combination change:** change the set or split of rooms used by an examination, including merging or splitting room allocations, through the room allocation engine.
4. **Two-examination timeslot swap:** exchange the timeslot assignments of two examinations and establish feasible room allocations for the affected examinations.

Randomly samples one of: timeslot change, room reallocation, room combination change (excluding one currently used room to force a split/merge alternative), and timeslot swap between two examinations in different timeslots. Each move uses BEST_FIT or SPREAD allocation strategies through the shared allocation engine. Affected room allocations are recomputed through that engine and every candidate is checked against H1–H14, including actual-interval aggregate occupancy (H6), availability coverage (H8), and shared-room separation/integrity policy (H7). Candidates that rely on missing or unverifiable sharing policy data are rejected with an explicit policy-unavailable reason and never accepted as feasible; candidates that violate constraints are rejected without mutating current/best state.

### Candidate Feasibility

For every candidate:

1. Generate the candidate in an isolated state without mutating the current or best solution.
2. Check all affected hard constraints H1–H14 and room allocations.
3. Reject the candidate if any hard constraint is violated.
4. Calculate the objective cost components and total \(C(S)\) for feasible candidates.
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
T_{next}=\alpha T_{current},\qquad 0<\alpha<1
\]

The standard geometric cooling schedule is used.

### Initial Parameters

| Parameter | Default |
|---|---:|
| Initial temperature | 100 |
| Minimum temperature | 0.1 |
| Cooling rate | 0.95 |
| Iterations per temperature | 500 |
| Maximum iterations | 50,000 |
| Random seed | 0 |

All parameters are configurable and must be validated before execution.

### Termination

Terminate when:

- Minimum temperature is reached.
- Maximum iteration count is reached.
- Another explicitly configured termination condition is satisfied.

### Optimization History

Record:

- Iteration number.
- Current solution cost.
- Best-so-far cost.
- Temperature.
- Accepted moves.
- Rejected infeasible candidates.

### Reproducibility

All randomized operations must use a controlled random-number generator initialized with the configured seed. Deterministic tie-breaking must be used wherever practical.

### Known Limitation

Feasible-only moves may restrict the reachable search space. Two feasible timetables may exist without a path of feasible single moves or swaps connecting them. Simulated Annealing is not guaranteed to reach a global optimum or even the best feasible solution.

### Complexity

Simulated Annealing cost depends on:

- Number of iterations.
- Candidate generation cost, including room allocation for affected examinations.
- Feasibility-check cost, including temporal and shared-room occupancy checks.
- Objective-function evaluation cost, including five soft components.

These costs should be measured separately where practical.

## 6.6 Algorithm Correctness Requirements

- Every algorithm must use the same hard-constraint definitions, policy interfaces, and reusable room-allocation engine.
- Every complete result must be independently validated against the original input and configuration, including reconstructed actual-interval occupancy and independently re-evaluated shared-room policy.
- Candidate generation must not mutate protected current or best solutions.
- Backtracking must restore all modified state, including room allocations and occupancy.
- Randomized behavior must support reproducibility.
- The system must not confuse heuristic failure or search-limit exhaustion with proven infeasibility, and missing policy configuration must be reported distinctly.
- A successful function return does not establish correctness without independent validation.
