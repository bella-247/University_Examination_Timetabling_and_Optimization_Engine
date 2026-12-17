# 10. Evaluation and Experimental Methodology

## 10.1 Purpose

The purpose of the experimental evaluation is to determine:

- Whether DSatur produces better initial timetables than First-Fit.
- Whether Simulated Annealing improves DSatur's initial timetable.
- What computational cost is associated with these improvements.
- How stable the optimization results are across random seeds.
- How sensitive the results are to selected objective-function parameters.

## 10.2 Algorithms Under Evaluation

### Algorithm A: First-Fit

A simple greedy baseline.

Examinations are processed in input order and assigned to the first feasible timeslot-room combination.

No backtracking is performed.

### Algorithm B: DSatur

A room-aware DSatur constructor using bounded backtracking.

Examinations are prioritized by saturation degree, with the specified tie-breaking rules.

### Algorithm C: DSatur + Simulated Annealing

DSatur generates the initial feasible timetable.

Simulated Annealing then attempts to reduce its soft-constraint cost.

All three algorithms use the same input data and hard-constraint definitions.

Their differences in search strategies and effort must be disclosed.

## 10.3 Evaluation Metrics

| Metric | Purpose |
|---|---|
| Feasibility | Determines whether all hard constraints are satisfied |
| Hard violations | Identifies correctness failures |
| Soft cost | Measures timetable quality |
| Timeslots used | Measures timetable compactness |
| Execution time | Measures computational efficiency |
| Search nodes | Measures constructor search effort |
| Room utilization | Measures assigned room-capacity usage |
| SA iterations | Measures optimization effort |
| Improvement percentage | Measures reduction in objective cost |

## 10.4 Improvement Percentage

\[
Improvement(\%)=
\frac{C_{initial}-C_{final}}{C_{initial}}\times100
\]

If the initial cost is zero, the percentage is undefined.

The system must report the initial and final costs rather than divide by zero.

## 10.5 Experimental Procedure

For each dataset:

1. Run First-Fit.
2. Run DSatur.
3. Independently validate each result.
4. Record scheduling status, runtime, and objective cost.
5. If DSatur produces a feasible timetable, run Simulated Annealing at least ten times using different seeds.
6. Independently validate every optimized result.
7. Record initial and final costs.
8. Record SA iterations and execution time.
9. Calculate summary statistics.
10. Compare the results.

## 10.6 Repeated-Run Statistics

For repeated SA experiments, report:

- Mean final objective cost.
- Minimum final objective cost.
- Maximum final objective cost.
- Standard deviation.
- Mean execution time.

Do not report only the best run.

If some runs fail or terminate without an improved result, retain and report those outcomes rather than silently excluding them.

## 10.7 Dataset Strategy

Initial evaluation will use synthetic datasets.

Synthetic datasets should vary in:

- Number of students.
- Number of examinations.
- Number of rooms.
- Number of timeslots.
- Enrollment density.
- Conflict graph density.
- Room capacity distribution.
- Examination duration distribution.
- Availability restrictions.

This allows controlled experiments.

Established examination-timetabling benchmark datasets may be considered later, provided their constraints can be mapped appropriately to the system.

Any dataset transformation must be documented.

## 10.8 Fair Comparison

The following must remain consistent:

- Dataset.
- Hard constraints.
- Soft-constraint objective.
- Machine environment.
- Measurement procedure.

However, First-Fit, DSatur, and DSatur + SA perform different amounts of search.

Their search effort must be reported rather than presented as identical.

For example, DSatur's backtracking-node count and SA's iteration count should be recorded separately.

## 10.9 Parameter Sensitivity

The initial objective weights are:

\[
(w_1,w_2,w_3)=(5,1,3)
\]

The evaluation should investigate alternative weight combinations.

The purpose is to determine whether changing policy priorities significantly changes the resulting timetable quality.

SA parameters may also be varied in controlled experiments.

Change one parameter group at a time where practical.

## 10.10 Experiment Records

Each experiment should record:

- Experiment identifier.
- Dataset identifier.
- Algorithm.
- Configuration.
- Random seed.
- Execution time.
- Scheduling status.
- Hard-constraint violations.
- Initial objective cost.
- Final objective cost.
- Iteration count.
- Search effort.
- Software environment.

## 10.11 Interpretation

A lower soft cost does not automatically establish that an algorithm is better in every respect.

Results must be interpreted alongside:

- Feasibility.
- Runtime.
- Search effort.
- Reproducibility.
- Objective-function assumptions.

A feasible timetable with a higher cost may still be preferable under different operational priorities.