# Algorithms Summary

This is a concise navigation entry point; authoritative specifications are in:

- [`docs/design/05-scheduling-constraints-and-objective.md`](../design/05-scheduling-constraints-and-objective.md) — hard constraints H1–H14, soft objectives S1–S5, C(S).
- [`docs/design/06-algorithm-specifications.md`](../design/06-algorithm-specifications.md) — First-Fit, DSatur, Simulated Annealing.
- [`docs/design/09-testing-and-acceptance-criteria.md`](../design/09-testing-and-acceptance-criteria.md) — testing requirements.
- [`docs/design/10-evaluation-and-experimental-methodology.md`](../design/10-evaluation-and-experimental-methodology.md) — comparison methodology.

## Shared Preparation and Representation

- One vertex per logical examination in an undirected weighted conflict graph; an edge joins examinations sharing at least one student, with weight equal to shared-student count.
- Student enrollment is derived from `Student.exam_ids`; cohorts are derived from `(department_id, academic_year)` and all sections of a cohort take their logical examination simultaneously.
- Timeslots map to actual datetimes; overlapping timeslots and skipped dates are valid.
- Room availability uses explicit `available_intervals` datetime windows (`null` unrestricted, empty unavailable, otherwise complete interval coverage by their union); availability never transfers across overlapping timeslots and must cover the full examination interval.
- Usable room capacity is `floor(physical_capacity * factor)`, default factor `0.5`, applied to total occupancy over actual overlapping intervals.
- Shared-room rules for different examinations are delegated to the configurable policy abstraction; missing/unverifiable policy is explicit and never replaced with invented numeric/layout rules.
- Every algorithm uses the shared room-allocation engine for single/multiple rooms and rollback; no algorithm implements private allocation logic.

## Implemented Core Algorithms

### First-Fit

Deterministic baseline in stable input exam order and chronological actual-start timeslot order. Selects the first feasible complete timeslot/room-allocation combination satisfying H1–H14 with no backtracking. Greedy failure is non-exhaustive: report `SEARCH_LIMIT_REACHED` with a non-proof reason, never `INFEASIBLE`; missing/unverifiable sharing policy is distinct.

### DSatur with Bounded Backtracking

Selects the unassigned examination with highest saturation degree (distinct neighboring timeslots, not summed edge weights), breaking ties by graph degree and stable exam ID. Generates complete feasible candidates using actual intervals, availability, aggregate occupancy, and sharing policy; orders deterministically; performs configurable bounded backtracking with complete state restoration. Reports `SCHEDULED`, `INFEASIBLE` only after complete exhaustion without a limit or policy block, or `SEARCH_LIMIT_REACHED` (including non-exhaustive failure). Worst-case complexity is exponential.

### Simulated Annealing

Starts from an independently validated feasible DSatur timetable. Explores timeslot changes, room reallocations, room-combination changes, and feasible swaps through the shared allocation engine with isolated candidate state and rollback. Rejects any hard-constraint or missing/unverifiable-policy violation. Acceptance probability is `1` for `Δ <= 0` and `exp(-Δ/T)` for `Δ > 0`; cooling is geometric. Maintains separate current and best feasible solutions, supports a configurable seed, records history, and makes no global-optimality guarantee.

## Objective and Constraints

Hard constraints H1–H14 are mandatory and never soft penalties. Soft objectives are round-based cohort fairness, room utilization, room fragmentation, student convenience, and timetable compactness, combined as:

`C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc`

Weighted defaults are equal `1.0` weights, fairness round unit `timeslot`, max exams per student per day `2`, same-day gap threshold `180` minutes, and unit convenience/compactness sub-weights; all are configurable and recorded. The implemented fairness formula is the exam-count-weighted variance of cohort mean normalized positions across chronologically ordered used rounds; its institutional acceptance remains a policy question.

## Validation and Experiments

Every construction/optimization result is checked by an independent validator that re-evaluates H1–H14 from original input/policies (including direct H2 cohort-index checks), reconstructed actual-interval occupancy, and sharing policy. Algorithm results report expected-but-unscheduled IDs via `unscheduled_exam_ids`; zero-enrollment examinations remain schedulable with empty allocations and are reported explicitly. See [`docs/evaluation/experiments.md`](../evaluation/experiments.md), [`docs/evaluation/benchmarks.md`](../evaluation/benchmarks.md), and document 10 for comparison methodology and measured small/medium/large results; see document 12 §12.11 for unresolved decisions.
