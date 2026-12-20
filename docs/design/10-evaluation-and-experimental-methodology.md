# 10. Evaluation and Experimental Methodology

## 10.1 Purpose

The purpose of experimental evaluation is to determine:

- Whether DSatur produces better initial timetables than First-Fit.
- Whether Simulated Annealing improves a feasible DSatur timetable.
- What computational cost is associated with construction, room allocation, and optimization.
- How stable results are across random seeds.
- How sensitive results are to objective weights, thresholds, usable-capacity policy, and search parameters.
- How shared-room, multi-room, overlapping timeslot, and availability scenarios affect feasibility, utilization, fragmentation, and runtime.
- Whether missing/unverifiable room-sharing policy is reported honestly rather than counted as feasibility.

## 10.2 Algorithms Under Evaluation

### Algorithm A: First-Fit

A deterministic greedy baseline. Examinations are processed in stable input order and assigned to the first feasible timeslot and room-allocation combination. No backtracking is performed.

### Algorithm B: DSatur with Bounded Backtracking

A room-aware, temporal-aware DSatur constructor using bounded backtracking with configurable search limits.

### Algorithm C: DSatur + Simulated Annealing

DSatur generates the initial feasible timetable. Simulated Annealing then attempts to reduce objective cost while preserving all hard constraints.

All algorithms use the same datasets, hard constraints, room capacity/sharing policy, objective definition, and measurement procedure. Their differences in search strategy and effort must be disclosed.

## 10.3 Evaluation Metrics

| Metric | Purpose |
|---|---|
| Feasibility / status | Determines whether the result is `SCHEDULED`, `INFEASIBLE`, `SEARCH_LIMIT_REACHED`, or an error |
| Hard-constraint violations | Identifies correctness failures across H1–H14 |
| Soft-objective cost `C(S)` | Measures timetable quality using weighted S1–S5 |
| Soft-objective components | Reports fairness, utilization, fragmentation, convenience, and compactness separately |
| Execution time | Measures computational efficiency |
| Scheduled / unscheduled examinations | Measures construction completeness; report expected-but-unscheduled IDs |
| Zero-enrollment examinations | Count and IDs of scheduled examinations with no enrolled students, reported explicitly |
| Peak memory (where practical) | Measured `tracemalloc` peak Python allocation or documented proxy |
| Room utilization | Measures occupancy against usable room capacity, including shared rooms |
| Cohort fairness | Measures round-based fairness across cohorts |
| Student gaps | Reports break/gap characteristics and two-hour-margin compliance |
| Rooms used | Measures how many rooms are used |
| Fragmentation | Measures unnecessary splitting across rooms |
| Timeslots used | Measures timetable compactness |
| Search iterations / search nodes | Measures construction and optimization effort |
| Improvement percentage | Measures reduction in objective cost when defined |

Hard-constraint violations must be reported separately and must never be averaged into the soft cost of a feasible timetable.

## 10.4 Improvement Percentage

\[
Improvement(\%)=
\frac{C_{initial}-C_{final}}{C_{initial}}\times100
\]

If the initial cost is zero, the percentage is undefined and must be reported as undefined rather than dividing by zero. Initial and final costs must still be reported.

## 10.5 Experimental Procedure

For each dataset:

1. Validate the dataset and derive cohorts, sections, and enrollments.
2. Run First-Fit.
3. Run DSatur with bounded backtracking.
4. Independently validate each result.
5. Record scheduling status, reason code, feasibility, hard-constraint violations, objective components and total, execution time, peak-memory proxy where practical, zero-enrollment count/IDs, expected-but-unscheduled counts/IDs, and search effort.
6. If DSatur produces a feasible timetable, run Simulated Annealing at least ten times using different seeds for repeated-run experiments.
7. Independently validate every optimized result.
8. Record initial and final objective components/total, SA iterations, accepted/rejected moves, search effort, and execution time.
9. Calculate summary statistics while retaining failed or limited runs in the report.
10. Compare results and document configuration and policy assumptions, including official enrollment policy and room-sharing policy/status.

The repository includes a deterministic small/medium/large benchmark suite (`data/benchmarks/`), eleven targeted scenario datasets (`data/benchmarks/scenarios/`), and configurable harnesses (`scheduler.evaluation.benchmarks`, `scheduler.evaluation.scenarios`, `scheduler.evaluation.sensitivity`) with raw records under `results/`. Measured outcomes are summarized in [`../evaluation/benchmarks.md`](../evaluation/benchmarks.md) and [`../evaluation/sensitivity.md`](../evaluation/sensitivity.md). The default benchmark harness runs ten distinct SA seeds when DSatur construction is feasible, retains failures/search-limit outcomes (and omits SA records for proven DSatur infeasibility), and measures untraced wall-clock `SchedulingService.run` time plus a separate `tracemalloc` peak Python allocation run. These finite synthetic experiments remain evidence for the committed configuration, not universal guarantees.

## 10.6 Repeated-Run Statistics

For repeated Simulated Annealing experiments, report:

- Mean final objective cost.
- Minimum final objective cost.
- Maximum final objective cost.
- Standard deviation.
- Mean execution time.
- Counts of statuses and failures.

Do not report only the best run. Runs that fail, stop at a search limit, or produce no improved result must be retained and reported rather than silently excluded.

## 10.7 Dataset Strategy

Initial evaluation includes the deterministic committed small/medium/large benchmark datasets (`data/benchmarks/small.json`, `medium.json`, `large.json`) generated from documented specs, eleven committed targeted scenarios (`standard`, `low_conflict`, `high_conflict`, `shared_room`, `availability_patterns`, `eligibility_restrictions`, `infeasible`, `search_limit`, `zero_enrollment`, `room_capacities`, `cohort_distributions`), plus synthetic datasets varying in:

- Number of departments and academic years.
- Number of cohorts and sections per department.
- Section sizes, including non-equal and non-50 sizes.
- Number of students and examinations.
- Enrollment density and conflict graph density.
- Number of rooms and physical/usable capacity distributions.
- Number of time periods and timeslots.
- Non-contiguous dates and overlapping timeslot definitions.
- Room availability restrictions across overlapping timeslots and actual examination intervals.
- Examination duration distributions.
- Eligibility and room availability restrictions.
- Cohort-synchronization, multi-room, shared-room, and missing/unverifiable sharing-policy scenarios.
- Validation scenarios for official cross-cohort enrollment rejection, legacy-setting reconciliation, zero-enrollment examinations, and referenced TimePeriod immutability where relevant to dataset generation.

Established external examination-timetabling benchmark datasets may be considered later if their structures and constraints can be mapped appropriately. Any dataset transformation must be documented.

## 10.8 Fair Comparison

The following must remain consistent across compared algorithms:

- Dataset and derived domain data.
- Hard constraints and policies.
- Soft-objective weights and thresholds.
- Machine environment.
- Measurement procedure.

The algorithms perform different amounts of search. Search nodes, SA iterations, room-allocation calls, and runtime should be reported separately rather than presenting search effort as identical.

## 10.9 Parameter Sensitivity

The evaluation should investigate:

- Alternative weights `(wf, wu, wr, ws, wc)` for S1–S5.
- Configurable thresholds in S4 and related policies.
- Different usable-capacity factors, including the default `0.5`.
- DSatur search-node limits.
- Simulated Annealing temperature, cooling, iterations, and seeds.
- Shared-room policy settings, where policies are defined.

Change one parameter group at a time where practical. The purpose is to understand sensitivity, not to claim universal optimal defaults. The implemented sensitivity harness (`scheduler.evaluation.sensitivity`) runs thirteen one-parameter-group variants with the same seed set: baseline; fairness weight zero/double; fairness round unit `day`; tight convenience thresholds; capacity factors `0.4`/`0.6`; DSatur search limit `5`; low/high SA budgets; sharing policy `ALLOW_ALL`; and shared-room scenario `ALLOWED_PAIRS`/`DENY_ALL`. Results and limitations are reported in [`../evaluation/sensitivity.md`](../evaluation/sensitivity.md).

## 10.10 Experiment Records

Each experiment should record:

- Experiment identifier.
- Dataset identifier and dataset characteristics.
- Algorithm.
- Configuration: usable-capacity factor, room-sharing policy and verification status, objective weights and thresholds, search limits, SA parameters.
- Resolved timeslot/period intervals used for the run where needed for reproducibility.
- Random seed.
- Execution time and peak-memory proxy where practical.
- Scheduling status and reason code.
- Hard-constraint violations and feasibility.
- Scheduled / unscheduled examination counts and IDs.
- Zero-enrollment examination count and IDs.
- Initial and final objective components and total cost.
- Room utilization, cohort fairness, student gaps, rooms used, fragmentation, and timeslots used.
- Iteration count and search effort (search nodes, allocations calls).
- Software and environment details where available.

## 10.11 Interpretation

A lower soft-objective cost does not automatically establish that an algorithm is better in every respect. Results must be interpreted alongside:

- Feasibility and validation status, including any policy-unverified status.
- Runtime and search effort.
- Reproducibility.
- Objective-function and policy assumptions, including unresolved room-sharing/separation rules, experimental objective defaults/fairness formula, and the official enrollment policy.
- Fairness, utilization, fragmentation, and student convenience components.

A feasible timetable with a higher cost may be preferable under different institutional priorities. Measured results must be distinguished from theoretical expectations.
